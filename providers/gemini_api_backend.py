# --- AUTO-SPLITTER: imports added by automated pass, please review ---
import config
from config import GEMINI_API_BASE, RESPONSE_MEMORY, SECRETS_FILE
from system_prompt import get_system_prompt
import json
import os
import re
import requests
import time

# --- from main.py, section 1 ---
# GEMINI API (OFFICIAL) SETUP — real API key, no browser/cookie hacks
# =============================================================================
#
# This is a SEPARATE code path from both consult_gemini (web-chat scraping)
# and the unused google-genai SDK client (_gemini_client) loaded above. It
# talks to Google's OFFICIAL OpenAI-compatible endpoint for the Gemini API:
#     https://ai.google.dev/gemini-api/docs/openai
# which means we can reuse the exact same plain-`requests` pipeline as
# OpenRouter (_openrouter_chat) — same request shape, same normalised
# response shape, same retry logic — instead of hand-rolling anything
# genai-SDK-specific. Structured tool calling (the `tools` schema already
# used everywhere else in this file) works natively here.
#
# API KEY SETUP (one-time):
#   1. Get a free key at https://aistudio.google.com/app/apikey
#   2. Add it to the SAME secrets file used everywhere else:
#      { "GEMINI_API_KEY": "AIza...", "OPENROUTER_API_KEY": "sk-or-v1-..." }
#
_GEMINI_API_AVAILABLE = False
_GEMINI_API_KEY        = None

# Key chain -- GEMINI_API_KEY, GEMINI_API_KEY_2, _3, _4, ... (any number, whichever are actually
# filled in), in slot order. _GEMINI_API_KEY_INDEX tracks which one the shared chain is currently
# on so repeated calls keep using the last-good key instead of restarting from the front.
#
# QUOTA / TPM HANDLING: when a key answers 429 it is put on a COOLDOWN (see _mark_key_cooldown)
# for as long as Google says (per-minute limits such as TPM/RPM reset within a minute; a daily
# quota is rechecked every few minutes). Every call picks a key that is NOT cooling down; when
# every key is cooling the call WAITS for the first one to recover and carries on, instead of
# failing -- so a turn never ends just because tokens-per-minute ran out, and rotation naturally
# returns to a key once its limit has reset.
_GEMINI_API_KEYS       = []
_GEMINI_API_KEY_INDEX  = 0

def _load_gemini_api():
    """Load GEMINI_API_KEY plus every GEMINI_API_KEY_<n> fallback (no upper limit on how many)
    from the shared secrets file (official API path)."""
    global _GEMINI_API_AVAILABLE, _GEMINI_API_KEY, _GEMINI_API_KEYS, _GEMINI_API_KEY_INDEX
    try:
        secrets_path = os.path.abspath(SECRETS_FILE)
        if not os.path.exists(secrets_path):
            return False, f"Secrets file not found: {secrets_path}"
        with open(secrets_path, "r", encoding="utf-8") as f:
            secrets = json.load(f)
        keys = config.collect_gemini_api_keys(secrets)
        with _KEY_USERS_LOCK:
            _GEMINI_API_KEYS = keys
            _GEMINI_API_KEY_INDEX = 0
            _GEMINI_API_KEY = keys[0] if keys else None
            _KEY_USERS.clear()
            # Forget cooldowns of keys that were removed; keep the ones still in the list so
            # adding a key mid-session doesn't make an exhausted key look fresh again.
            for _k in [k for k in _KEY_COOLDOWN if k not in keys]:
                _KEY_COOLDOWN.pop(_k, None)
            # Saving keys in Settings gives rejected keys a fresh chance (the user may have fixed them).
            for _k, (_until, _why) in list(_KEY_COOLDOWN.items()):
                if "rejected" in _why:
                    _KEY_COOLDOWN.pop(_k, None)
        if not keys:
            _GEMINI_API_AVAILABLE = False
            return False, "GEMINI_API_KEY is empty in secrets file."
        _GEMINI_API_AVAILABLE = True
        return True, "OK"
    except Exception as e:
        return False, str(e)


def _advance_gemini_api_key() -> bool:
    """Compatibility wrapper: rest the calling turn's current key (default per-minute cooldown)
    and report whether another key is usable RIGHT NOW. New code should use _mark_key_from_429()
    + _select_key() directly, which also know how long a key really has to rest."""
    _idx, _key = _active_key()
    _mark_key_cooldown(_key, _RATE_LIMIT_DEFAULT_COOLDOWN_S, "was reported exhausted")
    return _select_key()[2] <= 0


# ── Per-turn key pinning (concurrent conversation tabs) ──────────────────────
# With several tabs running at once, sharing ONE active key makes them fight over a single quota. When
# more than one Gemini key is configured, each running turn (state.TurnContext) is pinned to the
# least-used key of the chain, so two tabs naturally land on two different keys. A 429 then moves only
# THAT turn to another key (preferring the least-used one it hasn't tried yet) and never touches the
# shared chain pointer other turns/threads use. Turns with no pinned key behave exactly as before.
_KEY_USERS = {}                       # key index -> number of running turns pinned to it
_KEY_USERS_LOCK = __import__("threading").RLock()   # re-entrant: cooldown helpers are called while it is held

# ── Per-key cooldowns (quota / TPM exhaustion) ───────────────────────────────────────────────────
_KEY_COOLDOWN = {}                    # key string -> (usable-again epoch seconds, reason)
_RATE_LIMIT_DEFAULT_COOLDOWN_S = 62.0     # 429 with no retry hint: per-minute windows (TPM/RPM) reset within a minute
_RATE_LIMIT_MAX_COOLDOWN_S     = 120.0    # clamp on a server-suggested per-minute delay
_DAILY_COOLDOWN_S              = 600.0    # per-day quota can't recover soon: recheck every 10 minutes
_REJECTED_KEY_COOLDOWN_S       = 300.0    # invalid / revoked key: skip it for 5 minutes (re-saving keys in Settings clears this)
_ALL_KEYS_MAX_SINGLE_WAIT_S    = 180.0    # every key cooling: wait for the first to recover if that is within this
_ALL_KEYS_MAX_TOTAL_WAIT_S     = 600.0    # ...and give up on ONE call after this much total waiting (caller retries)


def _cooldown_left(key, now=None) -> float:
    """Seconds until `key` may be used again (0 when it is usable now)."""
    if not key:
        return 0.0
    now = time.time() if now is None else now
    with _KEY_USERS_LOCK:
        ent = _KEY_COOLDOWN.get(key)
        if not ent:
            return 0.0
        left = ent[0] - now
        if left <= 0:
            _KEY_COOLDOWN.pop(key, None)
            return 0.0
        return left


def _key_number(key) -> str:
    try:
        return f"#{_GEMINI_API_KEYS.index(key) + 1}"
    except ValueError:
        return "#?"


def _mark_key_cooldown(key, seconds, reason):
    """Rest `key` for `seconds` (never shortens a longer cooldown it already has)."""
    if not key:
        return
    now = time.time()
    until = now + max(0.0, seconds)
    with _KEY_USERS_LOCK:
        prev = _KEY_COOLDOWN.get(key)
        if prev and prev[0] > until:
            until = prev[0]
        _KEY_COOLDOWN[key] = (until, reason)
        total = len(_GEMINI_API_KEYS)
        usable = sum(1 for k in _GEMINI_API_KEYS if _cooldown_left(k, now) <= 0)
    print(f"   [Gemini API] Key {_key_number(key)} {reason} — resting it for {seconds:.0f}s "
          f"({usable}/{total} key(s) usable now)")


def _parse_rate_limit(container, headers=None):
    """Read Google's 429 body -> (retry_delay_seconds or None, is_daily_quota).
    Per-day quotas ('...PerDay...' quotaId) are flagged because Google still quotes a short
    retryDelay for them even though they won't actually recover for hours."""
    delay, daily = None, False
    try:
        if isinstance(container, list) and container:
            container = container[0]
        err = container.get("error", {}) if isinstance(container, dict) else {}
        for d in err.get("details") or []:
            if not isinstance(d, dict):
                continue
            t = str(d.get("@type", ""))
            if t.endswith("RetryInfo"):
                m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*s", str(d.get("retryDelay", "")))   # "34s" / "34.5s"
                if m:
                    delay = float(m.group(1))
            elif t.endswith("QuotaFailure"):
                for v in d.get("violations") or []:
                    if not isinstance(v, dict):
                        continue
                    qid = (str(v.get("quotaId", "")) + " " + str(v.get("quotaMetric", ""))).lower()
                    if "perday" in qid or "per_day" in qid:
                        daily = True
        if delay is None:
            m = re.search(r"retry in ([0-9]+(?:\.[0-9]+)?)\s*s", str(err.get("message", "")), re.I)
            if m:
                delay = float(m.group(1))
    except Exception:
        pass
    if delay is None and headers:
        try:
            ra = headers.get("Retry-After")
            if ra:
                delay = float(ra)
        except Exception:
            pass
    return delay, daily


def _mark_key_from_429(key, resp):
    """Put the key that just answered 429 on a cooldown sized from Google's own hint."""
    try:
        container = resp.json()
    except Exception:
        container = {}
    delay, daily = _parse_rate_limit(container, getattr(resp, "headers", None))
    if daily:
        _mark_key_cooldown(key, _DAILY_COOLDOWN_S, "hit its daily quota")
    else:
        base = _RATE_LIMIT_DEFAULT_COOLDOWN_S if delay is None else delay + 1.0
        _mark_key_cooldown(key, min(max(base, 5.0), _RATE_LIMIT_MAX_COOLDOWN_S),
                           "hit its per-minute limit (TPM/RPM)")


def _is_bad_key_response(status, body_text) -> bool:
    """True when Google rejected the KEY itself (invalid / revoked / no access), so the right move
    is another key, not a retry on this one."""
    if status in (401, 403):
        return True
    return status == 400 and "API_KEY_INVALID" in (body_text or "")


def _turn_ctx_with_pinned_key():
    try:
        from state import current_ctx
        c = current_ctx()
        if c is not None and c.gemini_key_index is not None and c.gemini_key_index < len(_GEMINI_API_KEYS):
            return c
    except Exception:
        pass
    return None


def acquire_turn_key(ctx):
    """Pin the least-used key to `ctx`. Returns the index, or None when pinning isn't useful
    (fewer than two keys configured)."""
    with _KEY_USERS_LOCK:
        n = len(_GEMINI_API_KEYS)
        if n < 2:
            ctx.gemini_key_index = None
            return None
        now = time.time()
        usable = [i for i in range(n) if _cooldown_left(_GEMINI_API_KEYS[i], now) <= 0] or list(range(n))
        idx = min(usable, key=lambda i: (_KEY_USERS.get(i, 0), 0 if i == _GEMINI_API_KEY_INDEX else 1, i))
        _KEY_USERS[idx] = _KEY_USERS.get(idx, 0) + 1
        ctx.gemini_key_index = idx
        ctx.gemini_keys_tried = set()
        return idx


def release_turn_key(ctx):
    with _KEY_USERS_LOCK:
        idx = ctx.gemini_key_index
        if idx is not None:
            _KEY_USERS[idx] = max(0, _KEY_USERS.get(idx, 1) - 1)
        ctx.gemini_key_index = None
        ctx.gemini_keys_tried = set()


def _select_key():
    """Choose the key the calling turn should use right now -> (index, key, wait_seconds).

    * The turn's current key (its pinned one, else the shared chain's) is used while it is not resting.
    * If it is resting, switch to a usable key: for a pinned turn the least-used one (so concurrent
      tabs stay spread out), for the shared chain the next one in round-robin order.
    * If EVERY key is resting, wait_seconds is how long until the first one recovers (the caller
      waits and asks again) -- the call is never failed just because all keys ran out of TPM.
    A key that has recovered is picked up again automatically, so rotation always comes back."""
    global _GEMINI_API_KEY, _GEMINI_API_KEY_INDEX
    with _KEY_USERS_LOCK:
        keys = _GEMINI_API_KEYS
        n = len(keys)
        if n == 0:
            return 0, None, 0.0
        ctx = _turn_ctx_with_pinned_key()
        cur = ctx.gemini_key_index if ctx is not None else _GEMINI_API_KEY_INDEX
        if not (0 <= cur < n):
            cur = 0
        now = time.time()
        if _cooldown_left(keys[cur], now) <= 0:
            return cur, keys[cur], 0.0
        usable = [i for i in range(n) if _cooldown_left(keys[i], now) <= 0]
        if not usable:
            soonest = min(_cooldown_left(k, now) for k in keys)
            return cur, keys[cur], max(soonest, 0.05)
        if ctx is not None:
            nxt = min(usable, key=lambda i: (_KEY_USERS.get(i, 0), (i - cur) % n))
            _KEY_USERS[cur] = max(0, _KEY_USERS.get(cur, 1) - 1)
            _KEY_USERS[nxt] = _KEY_USERS.get(nxt, 0) + 1
            ctx.gemini_key_index = nxt
        else:
            nxt = min(usable, key=lambda i: (i - cur) % n)
            _GEMINI_API_KEY_INDEX = nxt
            _GEMINI_API_KEY = keys[nxt]
    print(f"   [Gemini API] Switching key #{cur + 1} -> #{nxt + 1} of {n} (the first one is resting)")
    return nxt, keys[nxt], 0.0


def _active_key():
    """(index, key) for the calling turn: a key that is not resting (pinned one first, else the
    shared chain's). Falls back to the current key when every key is resting."""
    idx, key, _wait = _select_key()
    return idx, key


_gemini_api_load_ok, _gemini_api_load_msg = _load_gemini_api()


def _sanitize_messages_for_gemini_api(messages: list) -> list:
    """
    Midum's internal conversation_history uses a loose, Ollama-shaped
    message format that OpenRouter's backend tolerates/auto-repairs, but
    Google's OFFICIAL OpenAI-compatible endpoint validates strictly and will
    400 INVALID_ARGUMENT on it. Two specific things need fixing on the way
    out, without touching the shared internal format used by every other
    provider:

    1. Assistant `tool_calls` entries here have no "id" / "type": "function"
       — added by _openrouter_chat/_call_ollama's normaliser, but OpenAI's
       schema requires both, and the FOLLOWING "tool" role message must
       carry a matching "tool_call_id".
    2. `function.arguments` is stored as a Python dict internally, but the
       OpenAI/Gemini schema requires it to be a JSON-encoded STRING.

    This walks the message list once, assigns synthetic ids to any
    assistant tool_calls that are missing them, re-serialises arguments to
    strings, and threads matching tool_call_id values onto the immediately
    following "tool" messages (FIFO, since Midum only ever emits one tool
    call per step — see "tool_calls[:1]" in process_chat_turn).
    """
    sanitized    = []
    pending_calls = []  # list of (call_id, function_name), FIFO
    counter      = 0
    # Artifact attachments: inline images for the most recent attachment-bearing
    # user message(s); everything else is reachable through the artifact tools.
    try:
        import artifacts as _art
        _inline_idx = _art.inline_eligible_indices(messages)
    except Exception as _art_err:
        print(f"   [Gemini API] artifact inlining unavailable: {_art_err}")
        _art, _inline_idx = None, set()
    for _idx, m in enumerate(messages):
        m = dict(m)
        role = m.get("role")
        # Ollama-style raw-base64 `images` (screenshots, view_artifact) are not valid on
        # Google's endpoint -- lift them out and re-send as a following user message.
        imgs = m.pop("images", None)

        if role == "assistant" and m.get("tool_calls"):
            new_calls = []
            for tc in m["tool_calls"]:
                fn   = (tc or {}).get("function", {}) or {}
                name = fn.get("name", "")
                args = fn.get("arguments", {})
                if not isinstance(args, str):
                    try:
                        args = json.dumps(args)
                    except Exception:
                        args = "{}"
                call_id = tc.get("id") or f"call_{counter}"
                counter += 1
                pending_calls.append((call_id, name))
                new_calls.append({
                    "id": call_id,
                    "type": "function",
                    "function": {"name": name, "arguments": args},
                })
            m["tool_calls"] = new_calls
            if not m.get("content"):
                m["content"] = None   # OpenAI schema allows null content alongside tool_calls
            sanitized.append(m)

        elif role == "tool":
            # Google's endpoint maps "tool" messages to function_response and
            # requires "name" to be non-empty ("Name cannot be empty" 400s
            # otherwise) — Midum's internal format never sets it, so fill
            # both tool_call_id and name in from the matching pending call.
            call_id = m.get("tool_call_id")
            name    = m.get("name")
            if call_id and pending_calls:
                # find matching call by id (usually the front of the queue)
                for i, (cid, cname) in enumerate(pending_calls):
                    if cid == call_id:
                        name = name or cname
                        del pending_calls[i]
                        break
                else:
                    if not name and pending_calls:
                        _, name = pending_calls.pop(0)
            elif pending_calls:
                call_id, pending_name = pending_calls.pop(0)
                name = name or pending_name
            if not call_id:
                call_id = f"call_{counter}"
            if not name:
                name = "unknown_function"
            m["tool_call_id"] = call_id
            m["name"] = name
            sanitized.append(m)

        elif role == "user" and _art is not None and _idx in _inline_idx and isinstance(m.get("content"), str):
            try:
                parts = _art.build_user_parts(m["content"])
            except Exception as _part_err:
                print(f"   [Gemini API] could not inline attachments: {_part_err}")
                parts = None
            if parts:
                m["content"] = parts
            sanitized.append(m)

        else:
            sanitized.append(m)

        if imgs:
            img_parts = [{"type": "text", "text": "[Image result from the previous tool call]"}]
            for b64 in imgs:
                if not isinstance(b64, str) or not b64:
                    continue
                if b64.startswith("data:"):
                    url = b64
                else:
                    mime = "image/jpeg" if b64.startswith("/9j/") else "image/webp" if b64.startswith("UklGR") else "image/png"
                    url = f"data:{mime};base64,{b64}"
                img_parts.append({"type": "image_url", "image_url": {"url": url}})
            if len(img_parts) > 1:
                sanitized.append({"role": "user", "content": img_parts})

    return sanitized


def _split_thought_tags(content: str):
    """Google's OpenAI-compat endpoint puts thought summaries inline in `content` as
    <thought>...</thought> when include_thoughts is requested. Returns (thought_text, clean_content)
    so the summary can go to the thinking pill while the stored reply stays free of it."""
    parts = re.findall(r"<thought>(.*?)</thought>", content, flags=re.S)
    clean = re.sub(r"<thought>.*?</thought>", "", content, flags=re.S)
    if "<thought>" in clean:                     # unterminated (output cut off mid-thought)
        head, _, tail = clean.partition("<thought>")
        parts.append(tail)
        clean = head
    return "\n\n".join(p.strip() for p in parts if p.strip()), clean.strip()


def _notify_key_wait(kind, payload=None):
    """Show/hide the GUI's "This isn't an error -- retrying in Ns" pill while every key is resting.
    Only for a real user turn (a bound TurnContext); delegated sub-agents wait silently."""
    try:
        from state import current_ctx
        if current_ctx() is None:
            return
        import orchestration
        hook = getattr(orchestration, "_gemini_retry_hook", None)
        if hook:
            hook(kind, payload or {})
    except Exception:
        pass


def _wait_for_any_key(wait_s, waited_total, last_err):
    """Every key is resting (quota / TPM). Wait -- abortably -- for the first one to recover and
    return the new running total of time waited during this call. Raises only when the wait is
    hopeless for one call (e.g. every key hit its DAILY quota), so the caller can surface it."""
    n = len(_GEMINI_API_KEYS)
    if wait_s > _ALL_KEYS_MAX_SINGLE_WAIT_S or waited_total + wait_s > _ALL_KEYS_MAX_TOTAL_WAIT_S:
        raise RuntimeError(
            f"All {n} Gemini API key(s) are out of quota right now (the soonest one recovers in "
            f"~{max(1, round(wait_s / 60))} min). Last error: {last_err or 'rate limit'}")
    wait_s += 0.5
    print(f"   [Gemini API] All {n} key(s) are resting -- waiting {wait_s:.0f}s for the first one to recover...")
    _notify_key_wait("start", {
        "seconds": int(wait_s + 0.999), "attempt": 1, "max_attempts": 1,
        "reason": ("Every Gemini API key hit its rate limit" if n > 1 else "The Gemini API key hit its rate limit"),
    })
    try:
        from state import _abort_event
    except Exception:
        _abort_event = None
    deadline = time.time() + wait_s
    try:
        while True:
            left = deadline - time.time()
            if left <= 0:
                break
            if _abort_event is not None and _abort_event.is_set():
                raise RuntimeError("Aborted while waiting for a Gemini API key to recover.")
            time.sleep(min(0.2, left))
    finally:
        _notify_key_wait("end")
    return waited_total + wait_s


def _gemini_api_chat(messages: list, model: str = None, tools_schema: list = None,
                      timeout: int = 60, _retries: int = 2) -> dict:
    """
    Call Google's OFFICIAL Gemini API through its OpenAI-compatible
    /chat/completions endpoint. Returns a dict normalised to the SAME shape
    _call_ollama / _openrouter_chat produce:
        {"message": {"role": "assistant", "content": str, "tool_calls": [...] }}
    so process_chat_turn can treat every provider identically.

    Retries 502/503/504 (upstream overloaded) mirroring _openrouter_chat. A 429 (quota / TPM) is
    handled by KEY ROTATION instead: the key that hit it rests for as long as Google says, the call
    moves to a key that still has headroom, and if every key is resting it waits for the first one
    to recover and carries on -- the turn does not end because tokens-per-minute ran out. Raises
    RuntimeError with the actual error message from Gemini's response body on failure.
    """
    if not _GEMINI_API_AVAILABLE or not _GEMINI_API_KEY:
        raise RuntimeError(
            f"Gemini API not available: {_gemini_api_load_msg}. "
            f"Add GEMINI_API_KEY to {SECRETS_FILE}"
        )
    if requests is None:
        raise RuntimeError("requests library not installed: pip install requests")

    model = model or config.GEMINI_API_MODEL

    payload = {
        "model": model,
        "messages": _sanitize_messages_for_gemini_api(messages),
    }
    if tools_schema:
        payload["tools"] = tools_schema
    try:
        import thinking_level
        thinking_level.apply_gemini_api(payload, model)   # Model popup -> Thinking slider
    except Exception:
        pass
    # Ask Google for the thought SUMMARY so it can be shown in the thinking pills (it comes back
    # inline as <thought>...</thought>; see _split_thought_tags). Skipped when thinking is off.
    _thoughts_on = False
    if payload.get("reasoning_effort") != "none":
        payload["extra_body"] = {"google": {"thinking_config": {"include_thoughts": True}}}
        _thoughts_on = True

    last_err = None
    attempt = 0
    waited_total = 0.0      # seconds spent waiting for a key to recover during this one call
    n_429 = 0               # 429s seen during this one call (bounds a request that can never fit)
    while True:
        # Pick a key that is not resting; if EVERY key is resting, wait for the first to recover.
        _kidx, _key, _wait_s = _select_key()
        if _wait_s > 0:
            waited_total = _wait_for_any_key(_wait_s, waited_total, last_err)
            continue
        headers = {"Authorization": f"Bearer {_key}", "Content-Type": "application/json"}
        try:
            resp = requests.post(
                f"{GEMINI_API_BASE}/chat/completions",
                headers=headers, json=payload, timeout=timeout
            )

            try:
                data = resp.json()
            except Exception:
                data = {}

            if resp.status_code != 200:
                # Google's error body is sometimes a dict ({"error": {...}}) and
                # sometimes a single-element list ([{"error": {...}}]) — handle both.
                err_container = data
                if isinstance(err_container, list) and err_container:
                    err_container = err_container[0]
                err_obj = err_container.get("error", {}) if isinstance(err_container, dict) else {}
                err_msg = err_obj.get("message") or resp.text[:300] or f"HTTP {resp.status_code}"

                # A UI nicety must never fail the turn: if this model/endpoint rejects the thought-
                # summary request, drop it and re-send the same request without it.
                if (_thoughts_on and resp.status_code == 400
                        and not _is_bad_key_response(resp.status_code, resp.text)
                        and any(s in err_msg.lower() for s in ("thought", "thinking", "extra_body", "google", "unknown name", "reasoning"))):
                    payload.pop("extra_body", None)
                    _thoughts_on = False
                    print(f"   [Gemini API] Thought summaries not accepted here ({err_msg[:80]}) -- retrying without them")
                    continue

                # 429 = this key hit a quota (per-minute TPM/RPM, or its daily cap). Rest it for as
                # long as Google says and go straight round the loop: _select_key() then hands out
                # another key that still has headroom, or -- when every key is resting -- waits for
                # the first one to recover. The call is not failed just because tokens ran out.
                if resp.status_code == 429:
                    _mark_key_from_429(_key, resp)
                    last_err = err_msg
                    n_429 += 1
                    if n_429 > max(8, 4 * len(_GEMINI_API_KEYS)):
                        raise RuntimeError(
                            f"Gemini API error (429): {err_msg} (still rate-limited after cycling through "
                            f"{len(_GEMINI_API_KEYS)} key(s) repeatedly -- this request may be larger than "
                            f"the per-minute token limit)")
                    continue

                # The key itself was rejected (invalid / revoked): rest it and use another one --
                # a single bad key in a long list must not kill the turn.
                if _is_bad_key_response(resp.status_code, resp.text):
                    _mark_key_cooldown(_key, _REJECTED_KEY_COOLDOWN_S, f"was rejected (HTTP {resp.status_code})")
                    last_err = f"Gemini API error ({resp.status_code}): {err_msg}"
                    continue

                retryable = resp.status_code in (502, 503, 504)
                if retryable and attempt < _retries:
                    wait_s = 1.5 * (attempt + 1)
                    print(f"   [Gemini API] {resp.status_code} ({err_msg[:80]}) — "
                          f"retrying in {wait_s:.1f}s...")
                    time.sleep(wait_s)
                    last_err = err_msg
                    attempt += 1
                    continue

                raise RuntimeError(f"Gemini API error ({resp.status_code}): {err_msg}")

            if isinstance(data, dict) and data.get("error"):
                raise RuntimeError(f"Gemini API error: {data['error'].get('message', data['error'])}")

            break   # success

        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            last_err = str(e)
            if attempt < _retries:
                wait_s = 1.5 * (attempt + 1)
                print(f"   [Gemini API] Connection issue — retrying in {wait_s:.1f}s...")
                time.sleep(wait_s)
                continue
            raise RuntimeError(f"Gemini API connection failed after {_retries + 1} attempts: {last_err}")

    choice  = (data.get("choices") or [{}])[0]
    msg     = choice.get("message", {}) or {}
    content = msg.get("content") or ""
    raw_tool_calls = msg.get("tool_calls") or []
    thought_text = ""
    if isinstance(content, str) and "<thought>" in content:
        thought_text, content = _split_thought_tags(content)
    try:
        import thinking_level
        # Thought summary (stripped from content above, so it is never stored or re-sent) + token count.
        thinking_level.report("gemini_api", model,
                              thought_text or thinking_level.reasoning_text_from_message(msg),
                              thinking_level.reasoning_tokens_from_usage(data.get("usage")))
    except Exception:
        pass

    normalised_calls = []
    for tc in raw_tool_calls:
        fn = tc.get("function", {})
        args = fn.get("arguments", {})
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                pass
        normalised_calls.append({"function": {"name": fn.get("name", ""), "arguments": args}})

    return {
        "message": {
            "role": "assistant",
            "content": content,
            "tool_calls": normalised_calls,
        }
    }


# =============================================================================
# GEMINI FILES API (native, NOT the OpenAI-compat layer)
# =============================================================================
# Google's OpenAI-compatible endpoint cannot reference uploaded files, so the
# artifact system uploads attachments to the native Files API (kept ~48h) and
# the `analyze_artifact` tool calls native generateContent with the file URI.
# NOTE: uploaded files are scoped to the API key's project, so we remember which
# key (index in the fallback chain) did the upload and reuse that key for reads.

class GeminiFilesError(RuntimeError):
    def __init__(self, msg, status=None):
        super().__init__(msg)
        self.status = status


def _gemini_native_root() -> str:
    base = GEMINI_API_BASE.rstrip("/")
    if base.endswith("/openai"):
        base = base[: -len("/openai")]
    return base                                  # e.g. https://generativelanguage.googleapis.com/v1beta


def _gemini_upload_root() -> str:
    return _gemini_native_root().replace("/v1beta", "/upload/v1beta", 1)


def _gemini_key_at(index=None):
    """(index, key) for an explicit chain index, else the currently active key."""
    if index is not None and 0 <= index < len(_GEMINI_API_KEYS):
        return index, _GEMINI_API_KEYS[index]
    return _active_key()


def _files_error(resp) -> GeminiFilesError:
    msg = None
    try:
        j = resp.json()
        j = j[0] if isinstance(j, list) and j else j
        msg = (j.get("error") or {}).get("message")
    except Exception:
        pass
    return GeminiFilesError(f"Gemini API error ({resp.status_code}): {msg or resp.text[:200]}", resp.status_code)


def gemini_files_upload(path: str, mime_type: str, display_name: str = None, timeout: int = 900) -> dict:
    """Upload a local file to the Gemini Files API (resumable protocol). Returns the file
    resource dict plus ``key_index``. Rotates to the next key on 429 like the chat path."""
    if not _GEMINI_API_AVAILABLE or not _GEMINI_API_KEY:
        raise GeminiFilesError("No Gemini API key configured (GEMINI_API_KEY in the secrets file).")
    size = os.path.getsize(path)
    while True:
        idx, key = _gemini_key_at(None)
        start = requests.post(
            f"{_gemini_upload_root()}/files",
            headers={
                "x-goog-api-key": key,
                "X-Goog-Upload-Protocol": "resumable",
                "X-Goog-Upload-Command": "start",
                "X-Goog-Upload-Header-Content-Length": str(size),
                "X-Goog-Upload-Header-Content-Type": mime_type,
                "Content-Type": "application/json",
            },
            json={"file": {"display_name": (display_name or os.path.basename(path))[:128]}},
            timeout=60,
        )
        if start.status_code == 429:
            _mark_key_from_429(key, start)
            if _select_key()[2] <= 0:
                continue   # another key has headroom: start the upload again on it
        if start.status_code != 200:
            raise _files_error(start)
        upload_url = start.headers.get("x-goog-upload-url")
        if not upload_url:
            raise GeminiFilesError("Gemini Files API did not return an upload URL.")
        with open(path, "rb") as fh:
            up = requests.post(
                upload_url,
                headers={"Content-Length": str(size), "X-Goog-Upload-Offset": "0",
                         "X-Goog-Upload-Command": "upload, finalize"},
                data=fh, timeout=timeout,
            )
        if up.status_code != 200:
            raise _files_error(up)
        info = up.json().get("file") or {}
        break
    # Video/large files are PROCESSING for a bit before they can be referenced.
    deadline = time.time() + 180
    while info.get("state") == "PROCESSING" and time.time() < deadline:
        time.sleep(2)
        r = requests.get(f"{_gemini_native_root()}/{info['name']}", headers={"x-goog-api-key": key}, timeout=30)
        if r.status_code == 200:
            info = r.json()
    if info.get("state") in ("FAILED", "PROCESSING"):
        raise GeminiFilesError(f"Gemini could not process the file (state={info.get('state')}).")
    info["key_index"] = idx
    return info


def gemini_files_delete(name: str, key_index=None) -> bool:
    if not name or not _GEMINI_API_AVAILABLE:
        return False
    _, key = _gemini_key_at(key_index)
    try:
        r = requests.delete(f"{_gemini_native_root()}/{name}", headers={"x-goog-api-key": key}, timeout=30)
        return r.status_code in (200, 204, 404)
    except Exception:
        return False


def gemini_generate_with_files(prompt: str, files: list = None, inline: list = None, model: str = None,
                               system: str = None, key_index=None, timeout: int = 300) -> str:
    """Native generateContent call. ``files`` = [{"uri", "mime"}] (Files API),
    ``inline`` = [{"mime", "data"(base64)}]. Returns the model's text."""
    if not _GEMINI_API_AVAILABLE or not _GEMINI_API_KEY:
        raise GeminiFilesError("No Gemini API key configured.")
    model_id = (model or config.GEMINI_API_MODEL or "").split("/")[-1]
    parts = []
    for f in files or []:
        parts.append({"file_data": {"mime_type": f["mime"], "file_uri": f["uri"]}})
    for f in inline or []:
        parts.append({"inline_data": {"mime_type": f["mime"], "data": f["data"]}})
    parts.append({"text": prompt})
    body = {"contents": [{"role": "user", "parts": parts}]}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    last = None
    attempt = 0
    while attempt < 3:
        _, key = _gemini_key_at(key_index)
        resp = requests.post(f"{_gemini_native_root()}/models/{model_id}:generateContent",
                             headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                             json=body, timeout=timeout)
        if resp.status_code == 200:
            data = resp.json()
            cands = data.get("candidates") or []
            if not cands:
                raise GeminiFilesError(f"Gemini returned no answer (blocked?): {data.get('promptFeedback')}")
            out = "".join(p.get("text", "") for p in (cands[0].get("content") or {}).get("parts", [])
                          if not p.get("thought"))
            if not out.strip():
                raise GeminiFilesError(f"Gemini returned an empty answer (finishReason={cands[0].get('finishReason')}).")
            return out.strip()
        last = _files_error(resp)
        if resp.status_code == 429:
            _mark_key_from_429(key, resp)
            # Free to move to another key unless this call is pinned to the key that holds the files.
            if key_index is None and _select_key()[2] <= 0:
                continue
        if resp.status_code in (429, 500, 503) and attempt < 2:
            time.sleep(2 * (attempt + 1))
            attempt += 1
            continue
        break
    raise last or GeminiFilesError("Gemini request failed.")


def consult_gemini_api(prompt: str, context: str = "", model: str = None) -> str:
    """
    Send a plain reasoning/planning prompt to the OFFICIAL Gemini API (API
    key, not web chat) — no tool schema, text generation only. Same role as
    consult_openrouter/consult_gemini, but using the metered official API.
    """
    if not _GEMINI_API_AVAILABLE:
        return f"Gemini API is not available: {_gemini_api_load_msg}"

    full_prompt = prompt.strip()
    if context.strip():
        if len(context) > 60000:
            context = context[:30000] + "\n... [TRUNCATED] ...\n" + context[-30000:]
        full_prompt = "[CONTEXT]\n" + context.strip() + "\n\n[TASK]\n" + full_prompt

    try:
        use_model = model or config.GEMINI_API_MODEL
        print(f"   [Gemini API] Model: {use_model}")
        resp   = _gemini_api_chat(
            [{"role": "user", "content": full_prompt}],
            model=use_model
        )
        result = (resp["message"]["content"] or "").strip()
        print(f"   [Gemini API] Response received ({len(result)} chars)")
        return f"[Gemini-API/{use_model}]\n" + result
    except Exception as e:
        return f"Gemini API error: {str(e)}"


def delegate_to_gemini_api(task: str, context: str = "", model: str = None,
                            max_steps: int = 10) -> str:
    from orchestration import process_chat_turn
    """
    Mirror of delegate_to_openrouter(): hand `task` off to a fresh, FULLY
    TOOL-CAPABLE agent loop running on the official Gemini API — it can call
    UIA, CDP, filesystem, terminal, MCP tools, or any other tool Midum has,
    exactly like the primary loop, then reports back a final summary.

    Runs process_chat_turn on a brand-new isolated conversation seeded with
    the task, with force_provider="gemini_api" so it runs on the Gemini API
    regardless of the global MODEL_PROVIDER. Does NOT share conversation
    history with the outer loop — only the final summary comes back.
    """
    if not _GEMINI_API_AVAILABLE:
        return f"Gemini API is not available: {_gemini_api_load_msg}"

    use_model = model or config.GEMINI_API_MODEL
    print(f"   [Delegate → Gemini-API/{use_model}] Task: {task[:80]}")

    _saved_scratchpad = None
    try:
        if os.path.exists(RESPONSE_MEMORY):
            with open(RESPONSE_MEMORY, "r", encoding="utf-8") as f:
                _saved_scratchpad = f.read()
    except Exception:
        pass

    try:
        sub_system_prompt = get_system_prompt(
            effective_provider="gemini_api", effective_model=use_model
        )
        sub_system_prompt += (
            "\n\n━━━ DELEGATED TASK MODE ━━━\n"
            "You have been handed a specific task by Midum (the primary agent) to "
            "complete independently. You have FULL access to every tool listed above — "
            "act autonomously to complete it, calling tools directly rather than asking "
            "anyone for permission. When finished, reply with a clear plain-text summary "
            "of what you did and the result — this summary is relayed directly to the "
            "user, so make it complete and readable on its own."
        )

        task_message = task.strip()
        if context.strip():
            task_message = f"[CONTEXT FROM MIDUM]\n{context.strip()}\n\n[TASK]\n{task_message}"

        sub_history = [
            {"role": "system", "content": sub_system_prompt},
            {
                "role": "user",
                "content": (
                    f"{task_message}\n\n"
                    "[SYSTEM]: Act immediately. Execute the first tool call now. "
                    "Do not explain — just act. Give a final plain-text summary when done."
                ),
            },
        ]

        summary, sub_tool_outputs = process_chat_turn(
            sub_history,
            user_request=task,
            force_provider="gemini_api",
            force_model=use_model,
            max_steps=max_steps,
        )

        step_note = f" ({len(sub_tool_outputs)} tool call(s) executed)" if sub_tool_outputs else ""
        return f"[Gemini-API coworker/{use_model} — task complete{step_note}]\n{summary}"

    except Exception as e:
        return f"Delegation to Gemini API failed: {e}"

    finally:
        try:
            if _saved_scratchpad is not None:
                with open(RESPONSE_MEMORY, "w", encoding="utf-8") as f:
                    f.write(_saved_scratchpad)
        except Exception:
            pass


def set_gemini_api_model(model_id: str) -> str:
    """
    Switch config.GEMINI_API_MODEL at runtime — no restart needed. Applies
    immediately to consult_gemini_api, delegate_to_gemini_api, and (if
    MODEL_PROVIDER == "gemini_api") the primary execution loop.
    """

    old = config.GEMINI_API_MODEL
    new = model_id.strip()
    if not new:
        return "Error: empty model ID."
    config.GEMINI_API_MODEL = new
    print(f"🔀 [Gemini API model switched: '{old}' → '{new}']")
    return (
        f"Gemini API model switched: '{old}' → '{new}'. "
        f"This is in-memory only for the current session — edit config.GEMINI_API_MODEL "
        f"in main.py to make it the default on next launch."
    )


# =============================================================================

