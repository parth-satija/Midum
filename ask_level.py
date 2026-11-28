"""
ask_level.py -- the "Ask before acting" setting: how often, and about what, Midum asks the user
(or requests approval) instead of assuming.

WHAT IT DOES
------------
The Model popup in the prompt box has an "Ask before acting" slider with five stops:

    auto      add nothing; Midum uses its own judgement (the default behaviour)
    rarely    ask only when genuinely blocked, or before something destructive
    balanced  ask for missing essentials (where, what name, which approach) and before risky actions
    careful   ask about every consequential choice up front, and before anything that changes the system
    always    assume nothing: ask for details, present a plan, get approval before each change

The level is turned into a short instruction block that orchestration.process_chat_turn() injects
into the system message on EVERY model step (same mechanism as the step checklist), so a change on
the slider applies to the very next step. The questions themselves are asked through the existing
ask_user_* tools (tools/user_prompt_tools.py); this module only decides how eagerly to use them.

SCOPE
-----
* One GLOBAL setting (it expresses how the USER wants to be consulted, not a property of a model),
  stored in storage/ask_level.json: {"level": "balanced"}.
* Applies to the primary, user-facing loop only. orchestration skips the block for sub-agent and
  delegated runs, which have nobody to answer a dialog.

Imports nothing from the rest of the app except config.STORAGE_DIR, so the GUI Api and
orchestration can both import it without circular-import trouble.
"""

import json
import os
import threading

from config import STORAGE_DIR

ASK_LEVEL_FILE = os.path.join(STORAGE_DIR, "ask_level.json")

LEVELS = ("auto", "rarely", "balanced", "careful", "always")
NAMES = {"auto": "Auto", "rarely": "Rarely", "balanced": "Balanced", "careful": "Careful", "always": "Always"}
DEFAULT_LEVEL = "auto"

_lock = threading.RLock()
_cache = None


# ── persistence ───────────────────────────────────────────────────────────────
def _load() -> dict:
    global _cache
    with _lock:
        if _cache is not None:
            return _cache
        data = {}
        try:
            if os.path.exists(ASK_LEVEL_FILE):
                with open(ASK_LEVEL_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    data = loaded
        except Exception as e:
            print(f"⚠️ [AskLevel] Could not read {ASK_LEVEL_FILE}: {e}")
        _cache = data
        return _cache


def _save(data: dict) -> None:
    global _cache
    with _lock:
        _cache = data
        tmp = ASK_LEVEL_FILE + ".tmp"
        try:
            os.makedirs(os.path.dirname(ASK_LEVEL_FILE), exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, sort_keys=True)
            os.replace(tmp, ASK_LEVEL_FILE)   # atomic: never leaves a half-written file
        except Exception as e:
            print(f"⚠️ [AskLevel] Could not save {ASK_LEVEL_FILE}: {e}")


def get_level() -> str:
    """Saved level ('auto' when never set or the stored value is unrecognised)."""
    saved = _load().get("level")
    return saved if saved in LEVELS else DEFAULT_LEVEL


def set_level(level) -> str:
    level = (level or "").strip().lower()
    if level not in LEVELS:
        level = DEFAULT_LEVEL
    with _lock:
        data = dict(_load())
        if level == DEFAULT_LEVEL:
            data.pop("level", None)        # auto == no entry: keeps the file tidy
        else:
            data["level"] = level
        _save(data)
    return f"Ask level set to {NAMES[level]}."


# ── what the model sees ───────────────────────────────────────────────────────
_HOW_TO_ASK = (
    "HOW TO ASK: use the ask_user_* tools. ask_user_choice for 2-4 concrete options (put your recommended "
    "one first and leave allow_custom on), ask_user_text for free-form answers, ask_user_file_path to pick "
    "an existing file, ask_user_approval for approve/decline (state the exact action in message/details). "
    "Ask ONE question per step, the most consequential first, and let each answer shape the next; never ask "
    "what an earlier answer already settles. Never ask for something you can find out yourself with a tool "
    "(list the folder, read the file, check the workspace): look first, then ask only what is left. Once "
    "answered, act on it and do not re-ask. Asking is not stalling: skip trivia, and never ask the same "
    "question twice."
)

_CALCULATOR_EXAMPLE = (
    "EXAMPLE: the user says 'make a calculator in Python'. Do NOT silently pick a folder and write it. Ask "
    "where it should live (offer the current workspace and one or two sensible alternatives, allow a custom "
    "path) and what it needs (for instance command-line or windowed, which operations), then build it."
)

_LEVEL_RULES = {
    "rarely": (
        "Ask only when (a) you are genuinely blocked and cannot find the missing information yourself, or "
        "(b) the next step is destructive or irreversible (deleting, overwriting existing work, formatting, "
        "sending, spending). For everything else choose sensible defaults and state them in your final "
        "summary."
    ),
    "balanced": (
        "Before assuming anything the user would plausibly want to decide, ask: where files or projects "
        "should be created or saved, what to name them, which language, framework or library when the "
        "choice changes the result, and any requirement that is missing and essential. Assume freely on "
        "small details (formatting, variable names, minor structure) and mention those assumptions at the "
        "end. Ask for approval before destructive or far-reaching actions (deleting, overwriting, installing "
        "software, running an unfamiliar command, sending anything out)."
    ),
    "careful": (
        "Ask about every consequential choice before starting: location, name, structure, language or "
        "framework, dependencies, scope and key behaviours, and anything that affects what the user ends up "
        "with. Gather these with a short run of questions at the start (one per step, each building on the "
        "last), then do the work without further interruption unless something new and significant comes "
        "up. Ask for approval before any action that changes the user's system or files beyond what they "
        "have already approved: creating, overwriting or deleting files, installing, running commands with "
        "side effects, launching or closing apps, sending messages."
    ),
    "always": (
        "Assume nothing. Before any task beyond answering from what you already know or reading something "
        "harmlessly: (1) ask for the missing details, then (2) present a brief plan with the exact actions "
        "you intend (which files you will create or change and where, which commands you will run) through "
        "ask_user_approval, and proceed only once approved. Ask for approval again before any change to "
        "the user's system that the approved plan did not cover. Read-only steps (reading files, listing "
        "folders, searching) and your own bookkeeping never need approval. If approval is declined, ask "
        "what they want instead and do not retry the same thing."
    ),
}


def prompt_block(level: str = None) -> str:
    """System-prompt block for the given (default: saved) level; '' for 'auto'."""
    level = level or get_level()
    rule = _LEVEL_RULES.get(level)
    if not rule:
        return ""
    parts = [
        "",
        f"══ ASK LEVEL: {NAMES[level].upper()} (set by the user) ══",
        "This setting overrides the usual restraint on questions and the default of 'just proceed', and "
        "it takes precedence over the instruction to call no ask_user_* tools by default.",
        rule,
        _HOW_TO_ASK,
    ]
    if level in ("balanced", "careful", "always"):
        parts.append(_CALCULATOR_EXAMPLE)
    return "\n".join(parts)
