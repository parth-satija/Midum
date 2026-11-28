"""
thinking_level.py -- per-model "Thinking level" setting + provider translation.

WHAT IT DOES
------------
The Model popup in the prompt box has a Thinking slider with five stops:

    auto    send nothing; the model/provider uses its own default
    off     ask the model not to think (where the model allows that)
    low     |
    medium  |  how much reasoning effort the model should spend
    high    |

The choice is remembered PER provider+model (same keying as tool_discovery), so
switching to another model brings back the level you last used on that one.

Every provider speaks a different dialect for this; the helpers below are the
single place that translates a level into each of them:

    openrouter           payload["reasoning"] = {"effort": ...} / {"enabled": False}
    gemini_api           payload["reasoning_effort"]  (Google's OpenAI-compat endpoint)
    groq                 payload["reasoning_effort"]  (model-aware: gpt-oss / qwen3 only)
    litellm              kwargs["reasoning_effort"]   (LiteLLM maps it per provider)
    ollama / ollama_cloud  think=True/False, or "low"/"medium"/"high" for gpt-oss
    codex                the app-server turn "effort" (low/medium/high/none)
    gemini_web / openai_web  not applicable -- the web chats expose no such control

"auto" always means "add nothing", so a model that was never touched behaves
exactly as before this feature existed.

STORAGE
-------
storage/thinking_level.json:   {"models": {"gemini_api:gemini-2.5-flash": "high", ...}}
"""

import json
import os
import threading

from config import STORAGE_DIR

THINKING_FILE = os.path.join(STORAGE_DIR, "thinking_level.json")

LEVELS = ("auto", "off", "low", "medium", "high")
DEFAULT_LEVEL = "auto"

# Providers with no way to steer reasoning (they drive a consumer web chat).
UNSUPPORTED_PROVIDERS = {"gemini_web", "openai_web"}

_lock = threading.RLock()
_cache = None


# ── model identity (same rules as tool_discovery so GUI and runtime agree) ────
def _resolve(provider=None, model=None):
    from tool_discovery import resolve_model
    return resolve_model(provider, model)


def _key(provider, model) -> str:
    from tool_discovery import model_key
    return model_key(provider, model)


def applies(provider) -> bool:
    return (provider or "").strip().lower() not in UNSUPPORTED_PROVIDERS


# ── persistence ───────────────────────────────────────────────────────────────
def _load() -> dict:
    global _cache
    with _lock:
        if _cache is not None:
            return _cache
        data = {}
        try:
            if os.path.exists(THINKING_FILE):
                with open(THINKING_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    data = loaded
        except Exception as e:
            print(f"⚠️ [Thinking] Could not read {THINKING_FILE}: {e}")
        if not isinstance(data.get("models"), dict):
            data["models"] = {}
        _cache = data
        return _cache


def _save(data: dict) -> None:
    global _cache
    with _lock:
        _cache = data
        tmp = THINKING_FILE + ".tmp"
        try:
            os.makedirs(os.path.dirname(THINKING_FILE), exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, sort_keys=True)
            os.replace(tmp, THINKING_FILE)   # atomic: never leaves a half-written file
        except Exception as e:
            print(f"⚠️ [Thinking] Could not save {THINKING_FILE}: {e}")


def get_level(provider=None, model=None) -> str:
    """Saved level for this provider+model ('auto' when never set)."""
    provider, model = _resolve(provider, model)
    if not applies(provider):
        return DEFAULT_LEVEL
    saved = _load()["models"].get(_key(provider, model))
    return saved if saved in LEVELS else DEFAULT_LEVEL


def set_level(provider, model, level) -> str:
    provider, model = _resolve(provider, model)
    level = (level or "").strip().lower()
    if level not in LEVELS:
        level = DEFAULT_LEVEL
    key = _key(provider, model)
    with _lock:
        data = dict(_load())
        models = dict(data.get("models", {}))
        if level == DEFAULT_LEVEL:
            models.pop(key, None)          # auto == no entry: keeps the file tidy
        else:
            models[key] = level
        data["models"] = models
        _save(data)
    return f"Thinking level for '{key}' set to {level}."


# ── per-provider translation ──────────────────────────────────────────────────
def _active(provider, model):
    """(provider, model, level) -- level is 'auto' for unsupported providers."""
    provider, model = _resolve(provider, model)
    return provider, model, get_level(provider, model)


def apply_openrouter(payload: dict, model: str = None) -> dict:
    """OpenRouter's unified reasoning object (it translates per upstream model)."""
    _, _, level = _active("openrouter", model)
    if level == "auto":
        return payload
    if level == "off":
        payload["reasoning"] = {"enabled": False}
    else:
        payload["reasoning"] = {"effort": level}
    return payload


def apply_gemini_api(payload: dict, model: str = None) -> dict:
    """Google's OpenAI-compatible endpoint takes reasoning_effort directly."""
    _, m, level = _active("gemini_api", model)
    if level == "auto":
        return payload
    if level == "off":
        # The Pro models cannot switch thinking off entirely; ask for the least.
        payload["reasoning_effort"] = "low" if "pro" in (m or "").lower() else "none"
    else:
        payload["reasoning_effort"] = level
    return payload


def apply_groq(payload: dict, model: str = None) -> dict:
    """Groq only accepts reasoning_effort on some model families, and each family
    has its own vocabulary -- an unsupported value is a hard 400, so this is
    deliberately conservative and sends nothing for everything else."""
    _, m, level = _active("groq", model)
    m = (m or "").lower()
    if level == "auto":
        return payload
    if "gpt-oss" in m:                          # low | medium | high only
        payload["reasoning_effort"] = "low" if level == "off" else level
    elif "qwen3" in m or "qwen-3" in m:         # none | default only
        payload["reasoning_effort"] = "none" if level == "off" else "default"
    return payload


def litellm_kwargs(model: str = None) -> dict:
    """Extra kwargs for litellm.completion() (litellm.drop_params is already on)."""
    _, _, level = _active("litellm", model)
    if level == "auto":
        return {}
    return {"reasoning_effort": "none" if level == "off" else level}


def ollama_kwargs(provider: str = "ollama", model: str = None) -> dict:
    """Extra kwargs for ollama.chat(). gpt-oss ignores booleans and wants a
    level string; every other thinking model takes True/False."""
    _, m, level = _active(provider, model)
    if level == "auto":
        return {}
    if "gpt-oss" in (m or "").lower():
        return {"think": "low" if level == "off" else level}
    return {"think": level != "off"}


def codex_effort(model: str = None):
    """Effort string for a Codex turn, or None to keep config.CODEX_REASONING_EFFORT."""
    _, _, level = _active("codex", model)
    if level == "auto":
        return None
    return "none" if level == "off" else level


# ── showing the model's thinking in the chat ───────────────────────────────────────────────────────────────
# Providers call report() right after a model call with whatever reasoning the
# model returned. The GUI registers ONE listener (set_listener) that draws it in
# the chat. report() runs on the model-call thread, which carries the turn's
# context, so the listener's events route to the right conversation tab. The
# reasoning is deliberately NOT put into the stored message: it never gets
# re-sent to strict providers, and history/context size is unchanged.
_listener = None


def set_listener(fn) -> None:
    global _listener
    _listener = fn


def get_show_in_chat() -> bool:
    v = _load().get("show_in_chat")
    return True if v is None else bool(v)


def set_show_in_chat(on: bool) -> bool:
    with _lock:
        data = dict(_load())
        data["show_in_chat"] = bool(on)
        _save(data)
    return bool(on)


def _int_or_none(v):
    try:
        n = int(v)
        return n if n >= 0 else None
    except (TypeError, ValueError):
        return None


def reasoning_tokens_from_usage(usage) -> int:
    """Pull the reasoning-token count out of an OpenAI-shaped `usage` object or
    dict (completion_tokens_details.reasoning_tokens). None when not reported."""
    def g(o, k):
        if o is None:
            return None
        return o.get(k) if isinstance(o, dict) else getattr(o, k, None)
    det = g(usage, "completion_tokens_details") or g(usage, "output_tokens_details")
    return _int_or_none(g(det, "reasoning_tokens"))


def reasoning_text_from_message(msg) -> str:
    """Reasoning text from an OpenAI-shaped message (dict or object). Providers
    name the field differently: reasoning (OpenRouter, Groq), reasoning_content
    (DeepSeek / LiteLLM), thinking (Ollama)."""
    def g(o, k):
        if o is None:
            return None
        return o.get(k) if isinstance(o, dict) else getattr(o, k, None)
    for k in ("reasoning", "reasoning_content", "thinking"):
        v = g(msg, k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def report(provider, model, text="", tokens=None) -> None:
    """Tell the GUI the model just thought. `text` may be empty when the provider
    only reports a token count (e.g. Gemini API). Never raises."""
    try:
        text = (text or "").strip()
        tokens = _int_or_none(tokens)
        if not text and not tokens:
            return
        fn = _listener
        if fn is None or not get_show_in_chat():
            return
        approx = False
        if tokens is None:                       # no real count: rough estimate (~4 chars/token)
            tokens, approx = max(1, len(text) // 4), True
        fn({"provider": provider, "model": model or "", "text": text,
            "tokens": tokens, "approx": approx, "level": get_level(provider, model)})
    except Exception as e:
        print(f"⚠️ [Thinking] report failed: {e}")


def is_param_rejection(err) -> bool:
    """True when an error looks like 'this model doesn't support that thinking
    parameter' -- callers use it to retry once without the parameter instead of
    failing the whole turn because of a UI preference."""
    low = str(err).lower()
    return any(s in low for s in ("think", "reasoning", "effort")) and any(
        s in low for s in ("support", "invalid", "unknown", "unrecognized", "not allowed", "unexpected", "400")
    )
