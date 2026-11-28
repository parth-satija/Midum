# --- from main.py, section 1 ---
# 1. TOOL SCHEMAS
# =============================================================================

tools = [
    {
        "type": "function",
        "function": {
            "name": "manual_scan_app_layouts",
            "description": "Scan an active window to find its major layout containers (subtrees). Use this first when exploring a new app.",
            "parameters": {
                "type": "object",
                "properties": {
                    "window_title": {"type": "string", "description": "Exact title of the window (e.g., 'Gemini')."}
                },
                "required": ["window_title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manual_inspect_app_subtree",
            "description": "Scan a specific layout container (found via manual_scan_app_layouts) to reveal the interactive buttons and text fields inside it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "window_title": {"type": "string"},
                    "subtree_key": {"type": "string", "description": "The name or automation_id of the container."}
                },
                "required": ["window_title", "subtree_key"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "click_ui_element",
            "description": (
                "PREFERRED tool for interacting with desktop app UI elements (buttons, "
                "fields, menu items, close/minimize buttons, etc). ONE call does "
                "everything: finds the window, searches its ENTIRE UI tree for an "
                "element matching your plain-English description, and acts on it. "
                "Supports normal app windows AND Windows shell surfaces — pass "
                "window_title as 'taskbar', 'start', 'tray', 'desktop', "
                "'action center', 'search', or 'tray overflow' to interact with "
                "the Start button, system tray, notification area, clock, Wi-Fi, "
                "volume, battery, and other shell controls that have no normal title. "
                "Examples: click_ui_element('taskbar', 'Start') clicks the Start button. "
                "click_ui_element('tray', 'Wi-Fi') clicks the Wi-Fi tray icon. "
                "click_ui_element('tray overflow', 'Show hidden icons') opens the overflow. "
                "If this returns 'No element matched', it shows all available element "
                "names grouped by type — retry with one of those exact names. "
                "If it says canvas/WebGL, use fallback_click_text instead."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "window_title": {
                        "type": "string",
                        "description": (
                            "Window title or substring, OR a shell surface alias: "
                            "'taskbar', 'start', 'tray', 'desktop', 'action center', "
                            "'search', 'tray overflow', 'secondary taskbar'."
                        )
                    },
                    "description": {
                        "type": "string",
                        "description": "Plain-English description of the element, e.g. 'Close button', 'Send message', 'Start button', 'Wi-Fi'."
                    },
                    "action": {
                        "type": "string",
                        "description": "'click' (default), 'set_text', or 'get_text'.",
                        "enum": ["click", "set_text", "get_text"]
                    },
                    "text_to_type": {
                        "type": "string",
                        "description": "Required if action is 'set_text' — the text to enter."
                    }
                },
                "required": ["window_title", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "snapshot",
            "description": (
                "ONE tool that snapshots ALL visible, interactive elements into a numbered "
                "indexed table — works IDENTICALLY on a desktop app window (Discord, VS Code, "
                "Settings, any app) AND a browser tab. It is NOT browser-only. "
                "Returns: IDX | TYPE | NAME/LABEL | STATUS. "
                "Follow up with act(index, action) to interact by index — exact, never wrong. "
                "\n\n"
                "For DESKTOP WINDOWS: pass target='<window title>' e.g. target='Google Chrome', "
                "target='Visual Studio Code', target='taskbar', target='tray'. "
                "Uses UIA (Windows UI Automation) to read the app's accessibility tree. "
                "\n\n"
                "For BROWSER PAGES: pass target='browser' (reads the active tab) or "
                "target='browser:N' (reads tab N). "
                "Uses CDP (Chrome DevTools Protocol) to read the live DOM. "
                "Requires Chrome with --remote-debugging-port=9222. "
                "\n\n"
                "filter_type: optional, e.g. 'button', 'edit', 'link', 'input', 'tab', 'menuitem'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": (
                            "What to snapshot. "
                            "Desktop: canonical window title or shell alias ('Google Chrome', 'taskbar', 'tray'). "
                            "Browser page: 'browser' for active tab, 'browser:1' for tab 1."
                        )
                    },
                    "filter_type": {
                        "type": "string",
                        "description": "Optional type filter: 'button', 'edit', 'link', 'input', 'tab', 'menuitem', 'checkbox'."
                    }
                },
                "required": ["target"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "act",
            "description": (
                "Interact with an element from the last snapshot() call by its index. "
                "Works for both desktop windows and browser pages — same tool, same syntax. "
                "The index is exact: no scoring, no fuzzy matching, no wrong element. "
                "Always call snapshot(target) first, then act(index). "
                "\n\n"
                "action: 'click' (default), 'set_text' (type into a field), 'get_text'. "
                "target: same value you passed to snapshot() — needed to look up the right cache."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "Same target you passed to snapshot(). E.g. 'Google Chrome' or 'browser'."
                    },
                    "index": {
                        "type": "integer",
                        "description": "Element index from the snapshot() output."
                    },
                    "action": {
                        "type": "string",
                        "enum": ["click", "set_text", "get_text"],
                        "description": "'click' (default), 'set_text', or 'get_text'."
                    },
                    "text_to_type": {
                        "type": "string",
                        "description": "Required if action is 'set_text'."
                    }
                },
                "required": ["target", "index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manual_interact_with_ui",
            "description": (
                "Most tasks should use click_ui_element instead — it's a single call and "
                "has automatic coordinate fallback. Only use this if click_ui_element "
                "failed and you have an EXACT automation_id from manual_inspect_app_subtree."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "window_title": {"type": "string"},
                    "control_type": {"type": "string", "description": "'button', 'edit', 'text', etc."},
                    "search_property": {"type": "string", "description": "'automation_id', 'name', or 'class_name'"},
                    "property_value": {"type": "string", "description": "The target identifier value."},
                    "action": {"type": "string", "description": "'click', 'set_text', or 'get_text'"},
                    "text_to_type": {"type": "string", "description": "Only required if action is 'set_text'."}
                },
                "required": ["window_title", "control_type", "search_property", "property_value", "action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_gemini_app",
            "description": (
                "Sends a prompt to Gemini via the actual WEB CHAT INTERFACE "
                "(https://gemini.google.com/app) using the community `gemini_webapi` "
                "library — NOT a browser automation, NOT a desktop application, and NOT "
                "the metered developer API. It talks directly to Gemini's internal web "
                "endpoints using session cookies, so there's no page to load or button "
                "to click — just a plain request. Uses the free web app's own usage "
                "limits. Returns ONLY the single newest reply, never the full "
                "conversation history. Prefer consult_gemini for most cases — it already "
                "routes through this same mechanism, with no fallback to the metered API."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "The complex query, data processing prompt, or reasoning task to send to Gemini."
                    }
                },
                "required": ["prompt"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "manage_gemini_chat",
            "description": "Manage the Gemini application state by performing actions like starting a new chat or selecting a recent chat.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["new_chat", "open_recent"],
                        "description": "The action to perform."
                    },
                    "chat_name": {
                        "type": "string",
                        "description": "Required if action is 'open_recent'. The specific name of the chat to open."
                    }
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_active_windows",
            "description": "List all currently open and visible window titles on the desktop. Use this if you are unsure of the exact window_title to pass to the UI interaction tools.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_aggregated_text",
            "description": "Read text from a window or specific container by merging sibling TextControl elements into readable paragraphs.",
            "parameters": {
                "type": "object",
                "properties": {
                    "window_title": {"type": "string"},
                    "container_key": {"type": "string", "description": "Optional: Specific subtree key to read from."}
                },
                "required": ["window_title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_local_file",
            "description": "Read the contents of a local file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute or relative path to the file."}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_local_file",
            "description": "Completely overwrite or clear a file. Pass '' to wipe it clean.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path":    {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "append_local_file",
            "description": "Add content to the end of a file without modifying existing content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path":    {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "execute_terminal_command",
            "description": (
                "Run a PowerShell command on the local Windows machine, in a PERSISTENT PowerShell session: "
                "the working directory, $variables and imported modules carry over between calls, "
                "and the user watches every command and its output live in the Shell tab (PowerShell) "
                "and the Editor's terminal panel, like a real terminal. stderr is interleaved into the output. "
                "Do not run interactive programs that wait for keyboard input. "
                "To open an app: ALWAYS use Start-Process with the full path from paths.md. "
                "Example: Start-Process 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'. "
                "NEVER use 'start chrome', 'start firefox', or any shorthand — always the full path. "
                "If you do not know the path, call read_paths first."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command":           {"type": "string", "description": "The exact PowerShell command to execute."},
                    "working_directory": {"type": "string", "description": "Optional: absolute folder path to run from."},
                    "is_long_running":   {"type": "boolean", "description": "Optional: set true if the command may take a long time, otherwise the command will timeout after 30 seconds (e.g., >30s). Default false."}
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "execute_wsl_command",
            "description": (
                "Run a bash command in YOUR OWN persistent WSL2 Linux terminal -- "
                "think of this as your computer, separate from the user's Windows "
                "desktop that execute_terminal_command drives. The shell stays alive "
                "between calls (same working directory, exported env vars, background "
                "jobs, activated venvs, etc., exactly like a real interactive terminal "
                "you keep typing into), and the user's entire Windows filesystem is "
                "reachable at /mnt/<drive letter> (e.g. C:\\Users -> /mnt/c/Users), so "
                "you can read/write/build their real files from here too. Every command "
                "you run, and its output, streams live to the user's GUI in the Shell "
                "tab, where they can also type commands into this exact same session "
                "themselves -- treat it like a shared terminal the user is watching."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "The exact bash command to run."},
                    "timeout": {"type": "integer", "description": "Optional: max seconds to wait for output (default 60, max 300)."}
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "execute_python_code",
            "description": (
                "Run a snippet of Python code in an isolated sandbox subprocess (a "
                "brand-new interpreter, NOT Midum's own process) and get back "
                "whatever it printed to stdout/stderr. Use this for calculations, "
                "data processing, quick algorithms, testing logic, or parsing/"
                "transforming text — anything easier to solve with real code than "
                "with a terminal one-liner. There is NO persistent state between "
                "calls: each call starts a fresh interpreter, so print() whatever "
                "you need to see. NOT for UI interaction, launching apps, or "
                "anything needing Midum's own runtime — use the dedicated tools "
                "for those (execute_terminal_command, click_ui_element, etc)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "The Python code to run. Use print() to produce output you want to see."},
                    "timeout": {"type": "integer", "description": "Max seconds to allow before killing the process. Default 15, hard cap 60."}
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_internet",
            "description": (
                "Search the internet for real-time information or documentation. "
                "Returns a SIMPLE ANSWER (short, direct), a DETAILED ANSWER (aggregated "
                "from the top sources' snippets), and a list of WEBSITES/SOURCES with "
                "indices. Follow up with read_search_result(index) to pull the FULL text "
                "of any source directly (no browser needed) if the snippets aren't enough, "
                "or open_search_result(index) only if you need to actually view it in Chrome."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "start_screen_share",
            "description": (
                "VOICE MODE ONLY. Start LIVE screen viewing: from this call until "
                "stop_screen_share is called, a stream of screenshots is pushed "
                "continuously (about 1 frame/sec) into this same voice conversation "
                "as realtime video, so you can literally see the user's screen update "
                "as they talk and act, without needing to call a screenshot tool "
                "again for each glance. Use this when the user asks you to watch "
                "their screen, follow along with what they're doing, help them "
                "navigate a UI live, take notes on what's happening, or narrate/ "
                "guide them through something in real time. "
                "Call stop_screen_share as soon as live viewing is no longer needed "
                "(e.g. the user says stop, or the task requiring live viewing is "
                "done) — it keeps streaming until you explicitly stop it. "
                "You can still take real actions (click_ui_element, type_text, "
                "write_local_file for notes, etc.) while sharing is active; live "
                "video is just an additional input stream, not a replacement."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stop_screen_share",
            "description": (
                "VOICE MODE ONLY. Stop the live screen viewing started by "
                "start_screen_share — no more video frames are sent to this "
                "conversation until start_screen_share is called again. Call this "
                "once you no longer need to watch the screen live (task done, user "
                "asked you to stop, or you're switching to something that doesn't "
                "need visual follow-along) to save bandwidth and avoid stale context."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fallback_view_screen",
            "description": (
                "Capture a live screenshot of the desktop, downscaled to canvas size with a "
                "coordinate grid burned in. Use this when you need to visually inspect the screen "
                "or when you need to identify coordinates for fallback_click_grid. "
                "For text-heavy GUIs, prefer fallback_find_text over reading the grid manually."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fallback_find_text",
            "description": (
                "Use OCR (Tesseract) to locate a text string on the current screen. "
                "Returns the canvas coordinates of the best match and a full list of all detected "
                "text with their positions. Use this instead of reading the grid image when you "
                "want to click a button, label, or menu item that has visible text — it is faster "
                "and more accurate than visual grid estimation. "
                "Pass the exact text or a substring of it. Case-insensitive."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The text string to search for on screen. Case-insensitive substring match."
                    }
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fallback_click_grid",
            "description": (
                "Simulate a mouse click at canvas coordinates from the grid screenshot. "
                "Python scales these to real screen pixels automatically. "
                "Use this when you have read coordinates from the fallback_view_screen grid. "
                "For clicking text elements, prefer fallback_find_text which gives you "
                "precise coordinates without needing to read the grid."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {"type": "integer", "description": "Canvas x-coordinate from the grid screenshot."},
                    "y": {"type": "integer", "description": "Canvas y-coordinate from the grid screenshot."},
                    "click_type": {
                        "type": "string",
                        "description": "'left_click' (default), 'right_click', or 'double_click'.",
                        "enum": ["left_click", "right_click", "double_click"]
                    }
                },
                "required": ["x", "y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fallback_click_text",
            "description": (
                "Find a text element on screen using OCR and click it in one step. "
                "This is the most accurate way to click buttons, menu items, and labels. "
                "Use this whenever the element you want to click has readable text. "
                "If multiple matches exist, clicks the one with the highest OCR confidence."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The visible text of the element to click. Case-insensitive substring match."
                    },
                    "click_type": {
                        "type": "string",
                        "description": "'left_click' (default), 'right_click', or 'double_click'.",
                        "enum": ["left_click", "right_click", "double_click"]
                    }
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": (
                "Type text at the current cursor position using keyboard simulation. "
                "Always set expected_window to the title of the window you just clicked — "
                "this prevents accidentally typing into the wrong app (e.g. Midum's own terminal). "
                "Use special_key for Enter, Tab, Escape, F-keys etc."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text":            {"type": "string", "description": "The text to type."},
                    "special_key":     {"type": "string", "description": "Optional key to press after typing: 'Enter', 'Tab', 'Escape', 'F5', etc."},
                    "expected_window": {"type": "string", "description": "Title substring of the window that should be in the foreground. Typing is aborted if a different window is active."}
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_memory",
            "description": "Persist important information. 'target' must be 'master', 'project', or 'session'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target":  {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["target", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_current_goal",
            "description": "Update the current goal. Use goal='none' to clear when a task is done.",
            "parameters": {
                "type": "object",
                "properties": {
                    "goal":   {"type": "string"},
                    "reason": {"type": "string"}
                },
                "required": ["goal"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "load_skill",
            "description": "Load a skill file by name (without .md). Call list_skills first if unsure.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {"type": "string"}
                },
                "required": ["skill_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_skills",
            "description": "List all available skills with descriptions.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_instructions",
            "description": (
                "Read instructions.md — user preferences and behavioural rules "
                "(e.g. preferred command style, formatting, workflow habits). "
                "Consult before any task where HOW matters, not just what to do."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_instruction",
            "description": (
                "Add a preference or behavioural rule to instructions.md. "
                "Call when the user states a preference or corrects your behaviour."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "instruction": {"type": "string", "description": "The rule to record."}
                },
                "required": ["instruction"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_paths",
            "description": (
                "Read paths.md — absolute paths to apps, folders, and files. "
                "Consult when you need a path you are not certain of."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_path",
            "description": "Add a labelled path entry to paths.md.",
            "parameters": {
                "type": "object",
                "properties": {
                    "label": {"type": "string", "description": "Short name, e.g. 'Blender'."},
                    "path":  {"type": "string", "description": "Absolute path on disk."},
                    "note":  {"type": "string", "description": "Optional extra context."}
                },
                "required": ["label", "path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_domain_knowledge",
            "description": (
                "Create a domain-specific knowledge file (like commands.md but for a specific "
                "tool, e.g. blender_commands.md). Registered in domain_index.md."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name":            {"type": "string", "description": "snake_case name, no extension."},
                    "description":     {"type": "string", "description": "One-line description."},
                    "initial_content": {"type": "string", "description": "Optional seed content."}
                },
                "required": ["name", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_domain_knowledge",
            "description": "List all registered domain knowledge files with descriptions.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_domain_knowledge",
            "description": "Read a domain knowledge file by name (without .md extension).",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Filename without extension."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_domain_skill",
            "description": (
                "Create a domain-specific skill file for a tool or workflow. "
                "Stored in skills dir, registered in domain_skills_index.md and skills.md."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name":        {"type": "string", "description": "snake_case filename, no extension."},
                    "domain":      {"type": "string", "description": "Tool this belongs to, e.g. 'blender'."},
                    "description": {"type": "string", "description": "One-line description."},
                    "content":     {"type": "string", "description": "Full Markdown skill instructions."}
                },
                "required": ["name", "domain", "description", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_domain_skills",
            "description": "List all domain-specific skills grouped by domain.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consult_gemini",
            "description": (
                "DEFAULT consult tool — try this FIRST for reasoning/analysis/research tasks. "
                "Send a reasoning, analysis, or research task to a Gemini model via Google AI Studio. "
                "Use this when: (1) the user explicitly says 'ask Gemini' or 'consult Gemini', "
                "(2) the task requires deep reasoning, complex analysis, code review, architectural "
                "decisions, or multi-step planning that exceeds your own confident ability, "
                "(3) you need a second opinion or want to cross-check your own reasoning. "
                "Midum selects the most appropriate model automatically based on task complexity "
                "unless you specify task_type. "
                "Models available (free tier): "
                "quick=gemini-2.0-flash-lite (fast, simple tasks), "
                "balanced=gemini-2.0-flash (default, multi-step reasoning), "
                "hard=gemini-2.5-flash (complex analysis, long context), "
                "expert=gemini-2.5-pro (hardest problems, slowest)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "The full question or task for Gemini. Be specific and complete."
                    },
                    "task_type": {
                        "type": "string",
                        "description": "Model tier: 'auto' (default), 'quick', 'balanced', 'hard', or 'expert'."
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant context to include (file contents, memory, prior results)."
                    }
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consult_openrouter",
            "description": (
                "Send a reasoning, analysis, or research task to a model on OpenRouter "
                "(currently configured: see OPENROUTER_MODEL). "
                "This is a FALLBACK/explicit-request tool, not a default choice — prefer "
                "consult_gemini first. Only use consult_openrouter when: "
                "(1) the user explicitly says 'ask OpenRouter' or names OpenRouter, or "
                "(2) consult_gemini just failed/errored and you still need a second-brain "
                "answer. Do not reach for this casually as an alternative to Gemini."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "The full question or task for the model. Be specific and complete."
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant context to include (file contents, memory, prior results)."
                    },
                    "model": {
                        "type": "string",
                        "description": "Optional: override the default OpenRouter model ID for this call."
                    }
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_openrouter",
            "description": (
                "Hand off an entire task to OpenRouter as a real COWORKER, not just a "
                "text consultant. Unlike consult_openrouter (which only returns text), "
                "the OpenRouter model spun up here gets FULL access to every tool Midum "
                "has — it can click UI elements, run terminal commands, read/write files, "
                "browse the web, everything — and works through the task independently, "
                "then reports back a final summary that you relay to the user. "
                "\n\n"
                "Use this when a sub-task is complex enough to benefit from a stronger "
                "model actually DOING the work end-to-end (not just planning it), or "
                "when the user explicitly asks to delegate/offload something. "
                "\n\n"
                "This runs in an ISOLATED conversation — the delegate does not see your "
                "conversation history, only what you put in `task` and `context`. Be "
                "complete and specific in both."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": (
                            "The complete task to hand off, written as a self-contained "
                            "instruction — the delegate has no other context except this "
                            "and whatever you put in `context`."
                        )
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant background the delegate needs (file contents, prior findings, constraints)."
                    },
                    "model": {
                        "type": "string",
                        "description": "Optional: override the default OpenRouter model ID for this delegated task."
                    },
                    "max_steps": {
                        "type": "integer",
                        "description": "Optional: cap on tool-call steps the delegate can take before it must report back. Default 10."
                    }
                },
                "required": ["task"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_openrouter_models",
            "description": (
                "List models available on OpenRouter as a numbered indexed table "
                "(IDX | context length | free? | model ID). Defaults to free-tier models only. "
                "Follow up with set_openrouter_model_by_index(index) to switch the active model — "
                "this is the CHOOSE-pattern way to pick a model instead of typing an exact ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "free_only": {
                        "type": "boolean",
                        "description": "If true (default), only show free-tier models. Set false to see all models including paid."
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_openrouter_model_by_index",
            "description": "Switch the active OpenRouter model to the entry at `index` from list_openrouter_models.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Index from list_openrouter_models output."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_openrouter_model",
            "description": (
                "Switch the active OpenRouter model directly by its exact model ID "
                "(e.g. 'anthropic/claude-3.7-sonnet', 'meta-llama/llama-3.3-70b-instruct:free'). "
                "Use list_openrouter_models + set_openrouter_model_by_index instead if you don't "
                "know the exact ID. Takes effect immediately, no restart needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "model_id": {"type": "string", "description": "Exact OpenRouter model ID."}
                },
                "required": ["model_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consult_gemini_api",
            "description": (
                "Send a plain reasoning/planning prompt to Gemini via the OFFICIAL "
                "Google Gemini API (real API key, structured request — not the web-chat "
                "scraping used by consult_gemini). Returns text only, no tool access — "
                "use delegate_to_gemini_api instead if the task needs real actions taken."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "The question or planning prompt."},
                    "context": {"type": "string", "description": "Optional background context."},
                    "model": {
                        "type": "string",
                        "description": "Optional: override the default Gemini API model ID for this call."
                    }
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_gemini_api",
            "description": (
                "Hand off an entire task to the OFFICIAL Gemini API as a real COWORKER, "
                "not just a text consultant — same idea as delegate_to_openrouter but "
                "running on Gemini through a real API key with native structured tool "
                "calling (not the web-chat session used by delegate_to_gemini_web). The "
                "Gemini sub-agent gets FULL access to every tool Midum has — UI "
                "automation, terminal, files, browser, MCP servers, everything — and "
                "works through the task independently in an ISOLATED conversation, then "
                "reports back a final summary."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": (
                            "The complete task to hand off, written as a self-contained "
                            "instruction — the delegate has no other context except this "
                            "and whatever you put in `context`."
                        )
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant background the delegate needs (file contents, prior findings, constraints)."
                    },
                    "model": {
                        "type": "string",
                        "description": "Optional: override the default Gemini API model ID for this delegated task."
                    },
                    "max_steps": {
                        "type": "integer",
                        "description": "Optional: cap on tool-call steps the delegate can take before it must report back. Default 10."
                    }
                },
                "required": ["task"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_gemini_api_model",
            "description": (
                "Switch the active Gemini API model directly by its exact model ID "
                "(e.g. 'gemini-3.1-flash-lite'). Takes effect immediately, no restart needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "model_id": {"type": "string", "description": "Exact Gemini API model ID."}
                },
                "required": ["model_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consult_groq",
            "description": (
                "Send a reasoning, analysis, or research task to a model on GroqCloud "
                "(currently configured: see GROQ_MODEL) — GroqCloud's free tier gives "
                "fast inference with no credit card required. "
                "This is a FALLBACK/explicit-request tool, not a default choice — prefer "
                "consult_gemini first. Only use consult_groq when: "
                "(1) the user explicitly says 'ask Groq' or names GroqCloud, or "
                "(2) consult_gemini just failed/errored and you still need a second-brain "
                "answer. Do not reach for this casually as an alternative to Gemini."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "The full question or task for the model. Be specific and complete."
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant context to include (file contents, memory, prior results)."
                    },
                    "model": {
                        "type": "string",
                        "description": "Optional: override the default Groq model ID for this call."
                    }
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_groq",
            "description": (
                "Hand off an entire task to GroqCloud as a real COWORKER, not just a "
                "text consultant. Unlike consult_groq (which only returns text), "
                "the Groq model spun up here gets FULL access to every tool Midum "
                "has — it can click UI elements, run terminal commands, read/write files, "
                "browse the web, everything — and works through the task independently, "
                "then reports back a final summary that you relay to the user. GroqCloud "
                "runs on fast LPU hardware, so this is a good pick when the user wants "
                "quick free-tier turnaround on a delegated sub-task. "
                "\n\n"
                "This runs in an ISOLATED conversation — the delegate does not see your "
                "conversation history, only what you put in `task` and `context`. Be "
                "complete and specific in both."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": (
                            "The complete task to hand off, written as a self-contained "
                            "instruction — the delegate has no other context except this "
                            "and whatever you put in `context`."
                        )
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant background the delegate needs (file contents, prior findings, constraints)."
                    },
                    "model": {
                        "type": "string",
                        "description": "Optional: override the default Groq model ID for this delegated task."
                    },
                    "max_steps": {
                        "type": "integer",
                        "description": "Optional: cap on tool-call steps the delegate can take before it must report back. Default 10."
                    }
                },
                "required": ["task"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_groq_models",
            "description": (
                "List models currently available on GroqCloud as a numbered indexed "
                "table (IDX | model ID | owner). Follow up with "
                "set_groq_model_by_index(index) to switch the active model — this is "
                "the CHOOSE-pattern way to pick a model instead of typing an exact ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_groq_model_by_index",
            "description": "Switch the active Groq model to the entry at `index` from list_groq_models.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Index from list_groq_models output."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_groq_model",
            "description": (
                "Switch the active Groq model directly by its exact model ID "
                "(e.g. 'llama-3.3-70b-versatile', 'qwen/qwen3-32b'). "
                "Use list_groq_models + set_groq_model_by_index instead if you don't "
                "know the exact ID. Takes effect immediately, no restart needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "model_id": {"type": "string", "description": "Exact Groq model ID."}
                },
                "required": ["model_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consult_codex",
            "description": (
                "Send a reasoning, analysis, or coding-planning task to OpenAI Codex (signed-in "
                "ChatGPT account, no API key). Text only: the consulted model gets NO tools. "
                "Use only when the user explicitly asks for Codex, or as a second opinion "
                "after another consult tool failed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "The full question or task. Be specific and complete."},
                    "context": {"type": "string", "description": "Optional: relevant context (file contents, memory, prior results)."},
                    "model": {"type": "string", "description": "Optional: override the Codex model ID for this call."}
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_codex",
            "description": (
                "Hand off an entire task to Codex as a real COWORKER: it gets FULL access to every "
                "tool Midum has (through Midum's own permission system, never Codex's built-in "
                "tools), works independently, then reports back a final summary to relay to the user. "
                "\n\nThis runs in an ISOLATED conversation: the delegate sees only `task` and `context`. "
                "Be complete and specific in both."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {"type": "string", "description": "The complete, self-contained task to hand off."},
                    "context": {"type": "string", "description": "Optional: background the delegate needs."},
                    "model": {"type": "string", "description": "Optional: override the Codex model ID for this task."},
                    "max_steps": {"type": "integer", "description": "Optional: cap on tool-call steps before reporting back. Default 10."}
                },
                "required": ["task"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_codex_models",
            "description": (
                "List the models available to the signed-in Codex account as a numbered index. "
                "Follow up with set_codex_model_by_index(index) to switch."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_codex_model_by_index",
            "description": "Switch the active Codex model to the entry at `index` from list_codex_models.",
            "parameters": {
                "type": "object",
                "properties": {"index": {"type": "integer", "description": "Index from list_codex_models output."}},
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_codex_model",
            "description": (
                "Switch the active Codex model directly by exact model ID. Use list_codex_models + "
                "set_codex_model_by_index if you don't know the ID. Takes effect immediately."
            ),
            "parameters": {
                "type": "object",
                "properties": {"model_id": {"type": "string", "description": "Exact Codex model ID."}},
                "required": ["model_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consult_omniroute",
            "description": (
                "Send a reasoning, analysis, or research task to a model routed through "
                "your self-hosted OmniRoute gateway (currently configured: see "
                "OMNIROUTE_MODEL) — a single OpenAI-compatible endpoint in front of "
                "290+ providers/500+ models with its own auto-fallback. "
                "This is a FALLBACK/explicit-request tool, not a default choice — prefer "
                "consult_gemini first. Only use consult_omniroute when: "
                "(1) the user explicitly says 'ask OmniRoute' or names OmniRoute, or "
                "(2) consult_gemini just failed/errored and you still need a second-brain "
                "answer. Do not reach for this casually as an alternative to Gemini."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "The full question or task for the model. Be specific and complete."
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant context to include (file contents, memory, prior results)."
                    },
                    "model": {
                        "type": "string",
                        "description": "Optional: override the default OmniRoute model/route ID for this call."
                    }
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_omniroute",
            "description": (
                "Hand off an entire task to OmniRoute as a real COWORKER, not just a "
                "text consultant. Unlike consult_omniroute (which only returns text), "
                "the model spun up here gets FULL access to every tool Midum has — it "
                "can click UI elements, run terminal commands, read/write files, browse "
                "the web, everything — and works through the task independently, then "
                "reports back a final summary that you relay to the user. Good pick when "
                "you want OmniRoute's own cross-provider fallback backing a delegated "
                "sub-task. "
                "\n\n"
                "This runs in an ISOLATED conversation — the delegate does not see your "
                "conversation history, only what you put in `task` and `context`. Be "
                "complete and specific in both."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": (
                            "The complete task to hand off, written as a self-contained "
                            "instruction — the delegate has no other context except this "
                            "and whatever you put in `context`."
                        )
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant background the delegate needs (file contents, prior findings, constraints)."
                    },
                    "model": {
                        "type": "string",
                        "description": "Optional: override the default OmniRoute model/route ID for this delegated task."
                    },
                    "max_steps": {
                        "type": "integer",
                        "description": "Optional: cap on tool-call steps the delegate can take before it must report back. Default 10."
                    }
                },
                "required": ["task"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_omniroute_models",
            "description": (
                "List models/routing aliases currently available from your OmniRoute "
                "gateway as a numbered indexed table (IDX | model ID | owner). Follow up "
                "with set_omniroute_model_by_index(index) to switch the active model — "
                "this is the CHOOSE-pattern way to pick a model instead of typing an exact ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_omniroute_model_by_index",
            "description": "Switch the active OmniRoute model to the entry at `index` from list_omniroute_models.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Index from list_omniroute_models output."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_omniroute_model",
            "description": (
                "Switch the active OmniRoute model/route directly by its exact ID "
                "(e.g. 'auto/best-free', 'gh/claude-4.5-sonnet', 'gc/gemini-3-flash-preview'). "
                "Use list_omniroute_models + set_omniroute_model_by_index instead if you don't "
                "know the exact ID. Takes effect immediately, no restart needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "model_id": {"type": "string", "description": "Exact OmniRoute model/route ID."}
                },
                "required": ["model_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_gemini_web",
            "description": (
                "Hand off an entire task to Gemini (via the web-app account session, "
                "gemini_webapi) as a real COWORKER, not just a text consultant — "
                "same idea as delegate_to_openrouter but running on Gemini's own "
                "account session instead. The Gemini sub-agent gets FULL access to "
                "every tool Midum has and works through the task independently in "
                "an ISOLATED conversation (its own ChatSession), then reports back a "
                "final summary. Slower per-step than delegate_to_openrouter (each "
                "step is a real gemini.google.com round trip) — prefer "
                "delegate_to_openrouter unless the user specifically asks for Gemini."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": (
                            "The complete task to hand off, written as a self-contained "
                            "instruction — the delegate has no other context except this "
                            "and whatever you put in `context`."
                        )
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant background the delegate needs (file contents, prior findings, constraints)."
                    },
                    "max_steps": {
                        "type": "integer",
                        "description": "Optional: cap on tool-call steps the delegate can take before it must report back. Default 10."
                    }
                },
                "required": ["task"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_gemini_web_model",
            "description": (
                "Pin the model Gemini-web uses (when MODEL_PROVIDER=='gemini_web', or "
                "for delegate_to_gemini_web) to an exact model_name/display_name string "
                "(e.g. 'gemini-3-flash'). Pass an empty string to go back to "
                "auto-selecting the fastest available model at runtime."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "model_name": {"type": "string", "description": "Exact Gemini model name/display name, or '' for auto."}
                },
                "required": ["model_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_openai_web",
            "description": (
                "Hand off an entire task to ChatGPT (via the web-app account session, "
                "llm_cookie_bridge) as a real COWORKER, not just a text consultant — "
                "same idea as delegate_to_gemini_web but running on ChatGPT's own "
                "web-app account session instead of Gemini's. The ChatGPT sub-agent "
                "gets FULL access to every tool Midum has and works through the task "
                "independently in an ISOLATED conversation, then reports back a final "
                "summary. Slower per-step than delegate_to_openrouter (each step is a "
                "real chatgpt.com round trip, and this library resends the whole "
                "transcript each hop rather than using a persistent server-side "
                "session) — prefer delegate_to_openrouter unless the user specifically "
                "asks for ChatGPT."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": (
                            "The complete task to hand off, written as a self-contained "
                            "instruction — the delegate has no other context except this "
                            "and whatever you put in `context`."
                        )
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional: relevant background the delegate needs (file contents, prior findings, constraints)."
                    },
                    "max_steps": {
                        "type": "integer",
                        "description": "Optional: cap on tool-call steps the delegate can take before it must report back. Default 10."
                    }
                },
                "required": ["task"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "wait",
            "description": "Pause execution for a specific number of seconds. Use this when waiting for an application to launch, a web page to load, or a background process to complete.",
            "parameters": {
                "type": "object",
                "properties": {
                    "seconds": {
                        "type": "number",
                        "description": "The number of seconds to pause (can be a decimal, e.g., 1.5)."
                    }
                },
                "required": ["seconds"]
            }
        }
    },
    {"type":"function","function":{"name":"read_file_smart","description":"Read any file: txt/md/py/json/csv/html/.pdf(requires pymupdf)/.docx(requires mammoth). Returns chunk 1 for large files with chunk count — call read_file_chunk for rest.","parameters":{"type":"object","properties":{"path":{"type":"string","description":"Absolute path to the file."}},"required":["path"]}}},
    {"type":"function","function":{"name":"read_file_chunk","description":"Read chunk N (1-based) of a large file after read_file_smart reports multiple chunks.","parameters":{"type":"object","properties":{"path":{"type":"string"},"chunk_index":{"type":"integer","description":"1-based chunk number."}},"required":["path","chunk_index"]}}},
    {"type":"function","function":{"name":"write_docx_file","description":"Write a .docx Word document from Markdown-style text (# headings, **bold**). Requires python-docx: pip install python-docx.","parameters":{"type":"object","properties":{"path":{"type":"string","description":"Absolute path ending in .docx."},"content":{"type":"string","description":"Markdown-style text content."}},"required":["path","content"]}}},
    {
        "type": "function",
        "function": {
            "name": "generate_image",
            "description": (
                "Generate one or more images from a text prompt using Gemini's web app "
                "(gemini.google.com) via the free gemini_webapi session — the same session "
                "used by query_gemini_app/delegate_to_gemini_web. No image API key, no "
                "per-image metering, and the image is NOT saved to disk automatically — it's "
                "kept in memory and shown inline in the GUI chat with Download/Copy buttons "
                "the user can click if they want to keep it. Use this whenever the user asks "
                "you to create/generate/draw/make a picture or image."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "Detailed description of the image to generate, e.g. 'A watercolor painting of a lighthouse at sunset'."
                    },
                    "count": {
                        "type": "integer",
                        "description": "How many image variations to request (default 1)."
                    }
                },
                "required": ["prompt"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_flowchart",
            "description": (
                "Build and render a full explanatory flowchart in the chat (a real box-and-arrow "
                "diagram in the GUI, plus ASCII and Mermaid fallbacks in plain terminal mode). "
                "Use this any time you need to explain a process, decision tree, algorithm, or "
                "step-by-step system visually instead of (or in addition to) prose. "
                "\n\n"
                "SIMPLEST CASE — for a straight-line process, just pass 'steps' as a list of plain "
                "strings, one per box, in order: create_flowchart(title='Login flow', steps="
                "['User enters credentials', 'Validate password', 'Show dashboard']). Ids are "
                "auto-generated, steps are auto-connected in the order given, and the first/last "
                "are auto-marked start/end — no 'id', 'type', or 'next' fields needed at all. "
                "\n\n"
                "BRANCHING — only when you need a decision tree: give a step an explicit 'id' "
                "(or rely on the auto id shown in the description) and pass a top-level 'edges' "
                "list of {from, to, label} to wire up custom connections, e.g. a decision node "
                "with 'yes'/'no' branches to two different next steps. 'edges' overrides the "
                "automatic sequential chaining."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Short title for the flowchart."
                    },
                    "steps": {
                        "type": "array",
                        "description": (
                            "The steps/nodes of the flowchart, in order. Each item is EITHER a "
                            "plain string (just the label — id/type/connections are all inferred "
                            "automatically), OR an object {id?, label, type?, next?} for cases "
                            "needing more control. Mixing strings and objects in the same list is fine."
                        ),
                        "items": {
                            "description": (
                                "A plain string label, or an object with: 'label' (required text "
                                "shown in the box), 'id' (optional short identifier, auto-generated "
                                "from the label if omitted), 'type' (optional: start|process|"
                                "decision|io|end, inferred from connectivity if omitted), 'next' "
                                "(optional list of ids or {to, label} objects this step flows into — "
                                "only needed if not using the top-level 'edges' list instead)."
                            )
                        }
                    },
                    "edges": {
                        "type": "array",
                        "description": (
                            "OPTIONAL — only needed for branching/decision trees. A list of "
                            "connections between step ids, e.g. {\"from\": \"check_login\", \"to\": "
                            "\"show_dashboard\", \"label\": \"yes\"}. If omitted, steps are "
                            "auto-connected in the order given (a simple straight-line flow) — "
                            "leave this out entirely for linear processes."
                        ),
                        "items": {
                            "type": "object",
                            "properties": {
                                "from": {"type": "string", "description": "id of the source step."},
                                "to": {"type": "string", "description": "id of the destination step."},
                                "label": {"type": "string", "description": "Optional edge label, e.g. 'yes', 'no', 'on error'."}
                            },
                            "required": ["from", "to"]
                        }
                    }
                },
                "required": ["title", "steps"]
            }
        }
    },
    {"type":"function","function":{"name":"write_response_memory","description":"Overwrite the response scratchpad (response_memory.md). Call FIRST for any multi-step task with a numbered plan. Wiped automatically when set_current_goal(none) fires.","parameters":{"type":"object","properties":{"content":{"type":"string","description":"Plan, checklist, or notes."}},"required":["content"]}}},
    {"type":"function","function":{"name":"append_response_memory","description":"Append a note or partial result to the response scratchpad. Use to log progress and accumulate partial outputs during a task.","parameters":{"type":"object","properties":{"content":{"type":"string","description":"Note or partial result."}},"required":["content"]}}},
    {"type":"function","function":{"name":"read_response_memory","description":"Read the current response scratchpad to check your plan or assemble a final answer from accumulated notes.","parameters":{"type":"object","properties":{}}}},
    {
        "type": "function",
        "function": {
            "name": "say",
            "description": (
                "Show the user a short progress message RIGHT NOW, then keep working. Use it often "
                "during multi-step work: one line before a stretch of tool calls saying what you are "
                "about to do and why, and again at milestones, surprises and failures "
                "(e.g. say('Checking the config first, then fixing the import.')). "
                "One or two plain first-person sentences; describe only what you are doing or have "
                "actually found. It does no work itself and does NOT end the turn: your very NEXT step "
                "must be the real tool call it announced (never two say() calls in a row, never say() "
                "instead of acting). Put the final answer in your normal reply, not here. "
                "Works in voice mode too: it shows up as a chat message alongside the spoken conversation, "
                "useful for details (a list, a path, a long result) that are awkward to say aloud."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "The short text to show the user right now (1-2 sentences)."}
                },
                "required": ["message"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": (
                "List a directory as a numbered indexed table (IDX | TYPE | SIZE | NAME). "
                "PREFERRED over explore_path — returns an index you can act on. "
                "Follow up with open_path(path, index) to open a file or enter a subfolder."
                "Use 'current' as path to get the current working directory."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute path to the directory."}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_path",
            "description": (
                "Act on a directory entry from list_directory by index. "
                "Directories: drills in and returns another indexed listing. "
                "Files: reads and returns the file content."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path":  {"type": "string",  "description": "The same path you passed to list_directory."},
                    "index": {"type": "integer", "description": "Entry index from list_directory output."}
                },
                "required": ["path", "index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_file",
            "description": (
                "Search for a file by name under a root directory. "
                "Returns a numbered indexed list of all matches. "
                "Follow up with open_path_by_index(index) to open the chosen file."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename":    {"type": "string", "description": "Filename or substring to search for."},
                    "search_root": {"type": "string", "description": "Optional: directory to search under. Defaults to home directory."}
                },
                "required": ["filename"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_path_by_index",
            "description": "Open/read a file from the last find_file() result by index.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Index from find_file output."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_skills_indexed",
            "description": (
                "List all available skills as a numbered indexed table. "
                "PREFERRED over list_skills — returns an index. "
                "Follow up with load_skill_by_index(index)."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "load_skill_by_index",
            "description": "Load a skill from the list_skills_indexed snapshot by index.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Index from list_skills_indexed output."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_paths_indexed",
            "description": (
                "Parse paths.md into a numbered indexed table (IDX | LABEL | PATH). "
                "PREFERRED over read_paths — returns an index. "
                "Follow up with get_path(index) to retrieve the exact path string."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_path",
            "description": "Return the full path string for an entry from list_paths_indexed by index.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Index from list_paths_indexed output."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_domain_knowledge_indexed",
            "description": (
                "List domain knowledge files as a numbered indexed table. "
                "PREFERRED over list_domain_knowledge. "
                "Follow up with read_domain_by_index(index)."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_domain_by_index",
            "description": "Read a domain knowledge file by its index from list_domain_knowledge_indexed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "Index from list_domain_knowledge_indexed output."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_domain_skills_indexed",
            "description": (
                "List all domain skills as a numbered indexed table grouped by domain. "
                "PREFERRED over list_domain_skills. "
                "Follow up with load_skill(name) using the name shown."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_search_result",
            "description": (
                "Open a web search result from the last search_internet call by index. "
                "Much faster than typing the URL manually. "
                "Call search_internet first, then open_search_result(index) to open the chosen result. "
                "Only use this if you need to VISUALLY view/interact with the page in Chrome — "
                "if you just need to read its content, use read_search_result(index) instead, "
                "which is much faster and doesn't require opening a browser window."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "index":   {"type": "integer", "description": "Result index from search_internet output (0-based)."},
                    "browser": {"type": "string",  "description": "Browser to open in: 'chrome' (default), 'brave', 'firefox', 'edge'."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_search_result",
            "description": (
                "Fetch and read the FULL text content of a web search result by index, "
                "directly over HTTP — NO Chrome window, NO browser, NO CDP needed. "
                "This is the PREFERRED way to read what's on a search result page: it's "
                "much faster than open_search_result() + read_browser_page() and doesn't "
                "disturb the user's desktop. Call search_internet(query) first to populate "
                "the index. Large pages are chunked — pass chunk_index (1-based) for more."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "index":       {"type": "integer", "description": "Result index from search_internet output (0-based)."},
                    "chunk_index": {"type": "integer", "description": "1-based chunk number for large pages. Default 1."}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ocr_snapshot",
            "description": (
                "Take a screenshot and OCR the entire screen into a numbered indexed table "
                "(IDX | CONF | CX | CY | TEXT). "
                "PREFERRED over fallback_find_text when you want to see all text at once. "
                "Follow up with click_ocr_index(index) to click any element by index. "
                "Use when UIA returns no elements (canvas/WebGL apps, games, etc)."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "click_ocr_index",
            "description": "Click a text element from the last ocr_snapshot() by index. Exact — no text matching needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index":      {"type": "integer", "description": "Index from ocr_snapshot output."},
                    "click_type": {"type": "string",  "description": "'left_click' (default), 'right_click', or 'double_click'.", "enum": ["left_click", "right_click", "double_click"]}
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_browser_page",
            "description": (
                "Read the full text content of the currently active browser tab using Chrome DevTools Protocol (CDP). "
                "Returns the page title, URL, and clean readable text extracted from the DOM — "
                "NO HTML tags, just the actual text content. "
                "Works on ANY page including Google results, articles, YouTube descriptions, etc. "
                "Use this instead of read_aggregated_text for browser content — UIA cannot read web page text. "
                "Requires Chrome to be running with remote debugging enabled (see setup note)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tab_index": {
                        "type": "integer",
                        "description": "Which tab to read (0 = first/active tab, 1 = second tab, etc). Default 0."
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_browser_tabs",
            "description": (
                "List all open tabs in Chrome as a numbered indexed table (IDX | TITLE | URL). "
                "Follow up with read_browser_page(tab_index=N) or open_url to navigate."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_js_in_browser",
            "description": (
                "Execute arbitrary JavaScript in the current browser tab via CDP and return the result. "
                "Use for reading page data that other tools can't reach: "
                "document.title, element values, computed content, etc. "
                "Example: run_js_in_browser(\"document.title\") returns the page title. "
                "Example: run_js_in_browser(\"document.querySelector('h1').textContent\") reads the first heading."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "script":    {"type": "string",  "description": "JavaScript expression or statement to execute."},
                    "tab_index": {"type": "integer", "description": "Tab index (0 = active). Default 0."}
                },
                "required": ["script"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_url",
            "description": (
                "Open a URL directly in Chrome (or the default browser). "
                "This is the fastest way to navigate — ONE call replaces: "
                "click address bar → type URL → press Enter. "
                "If Chrome is already open, the URL opens in a new tab. "
                "If Chrome is not open, it launches Chrome and opens the URL. "
                "Prefer this over manually clicking the address bar and typing."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": (
                            "The full URL to open, e.g. 'https://youtube.com', "
                            "'https://google.com/search?q=python'. "
                            "http:// or https:// prefix is added automatically if missing."
                        )
                    },
                    "browser": {
                        "type": "string",
                        "description": (
                            "Which browser to use: 'chrome' (default), 'brave', 'firefox', 'edge', "
                            "or 'default' to use the system default browser."
                        ),
                        "enum": ["chrome", "brave", "firefox", "edge", "default"]
                    }
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_mcp_servers",
            "description": (
                "List connected MCP (Model Context Protocol) servers ONLY — names, "
                "connection status, and tool COUNT, not the tools themselves. "
                "Always call this first before using any MCP server. Follow up with "
                "show_server_tools(server) to see what a specific server offers."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "show_server_tools",
            "description": (
                "Show the tool names, descriptions, and JSON input schemas for ONE "
                "connected MCP server. Call list_mcp_servers() first to get the "
                "server's index or name. Use this right before call_mcp_tool so you "
                "know the exact tool_name and arguments shape to send."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "server": {
                        "type": "string",
                        "description": "Server index (e.g. '0') or name, from list_mcp_servers()."
                    }
                },
                "required": ["server"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "call_mcp_tool",
            "description": (
                "Call ANY tool on ANY connected MCP server. This is the single, "
                "uniform way to invoke MCP tools — check show_server_tools(server) "
                "first for the exact tool_name and the arguments it expects."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "server": {
                        "type": "string",
                        "description": "Server index (e.g. '0') or name, from list_mcp_servers()."
                    },
                    "tool_name": {
                        "type": "string",
                        "description": "Exact tool name, from show_server_tools()."
                    },
                    "arguments": {
                        "type": "object",
                        "description": (
                            "Arguments object matching that tool's input schema "
                            "(from show_server_tools()). Use {} if it takes none."
                        )
                    }
                },
                "required": ["server", "tool_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "connect_mcp_server",
            "description": (
                "Connect a new MCP server and (by default) remember it for future "
                "startups — the easy way to add a server. Use transport='stdio' for "
                "a local server launched as a subprocess (command + args), or "
                "transport='http'/'sse' for a remote server reachable by URL."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "A short unique name for this server, e.g. 'filesystem'."},
                    "transport": {
                        "type": "string",
                        "enum": ["stdio", "http", "sse"],
                        "description": "How to connect. 'stdio' for a local subprocess, 'http' or 'sse' for a remote URL."
                    },
                    "command": {"type": "string", "description": "Executable to launch (stdio only), e.g. 'npx' or 'python'."},
                    "args": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Command-line arguments (stdio only), e.g. ['-y', '@modelcontextprotocol/server-filesystem', '/home/user']."
                    },
                    "url": {"type": "string", "description": "Server URL (http/sse only)."},
                    "env": {"type": "object", "description": "Extra environment variables for the subprocess (stdio only)."},
                    "headers": {"type": "object", "description": "Extra HTTP headers, e.g. an Authorization token (http/sse only)."},
                    "persist": {
                        "type": "boolean",
                        "description": "Save to storage/mcp_servers.json so it auto-connects next startup. Default true."
                    }
                },
                "required": ["name", "transport"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "disconnect_mcp_server",
            "description": "Disconnect a connected MCP server. Optionally forget it so it stops auto-connecting on future startups.",
            "parameters": {
                "type": "object",
                "properties": {
                    "server": {"type": "string", "description": "Server index (e.g. '0') or name, from list_mcp_servers()."},
                    "forget": {"type": "boolean", "description": "Also remove it from storage/mcp_servers.json. Default false."}
                },
                "required": ["server"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_saved_flows",
            "description": (
                "List every saved Flow (a saved sequence of tool calls built visually "
                "in the Flows tab) with a one-line description each -- cheap, on-demand "
                "discovery, exactly mirroring list_mcp_servers() for MCP servers. Flows "
                "tagged [PROMOTED] in this listing are ALSO directly callable by their "
                "own name without this discovery step at all. Follow up with "
                "run_flow(name) to execute one."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_flow",
            "description": (
                "Run a saved Flow by exact name (see list_saved_flows()). A Flow is a "
                "sequence of tool calls built visually as a node graph in the Flows tab; "
                "running it executes that whole sequence in order and returns the result "
                "of its last step."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Exact flow name, from list_saved_flows()."}
                },
                "required": ["name"],
            },
        },
    },
    # ── GUI user-interaction tools ─────────────────────────────────────────────
    # Optional, situational. Default is to call NONE of these. Use one only
    # when you actually need something specific from the user that you can't
    # reasonably infer or find yourself. Several can be called in the same turn.
    {
        "type": "function",
        "function": {
            "name": "ask_user_text",
            "description": (
                "Pop up a GUI textbox and ask the user to type a free-form answer. "
                "Use for anything with no fixed set of options — a name, a value, "
                "clarifying detail, etc. Blocks until the user submits or cancels."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "The question/instruction shown above the textbox."},
                    "title": {"type": "string", "description": "Dialog window title. Optional."}
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ask_user_file_path",
            "description": (
                "Pop up a native file-picker dialog. Use this whenever the user tells "
                "you to open/read/edit/save a file but does not give you a path — ask "
                "instead of guessing. Blocks until the user picks a file or cancels."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "Dialog title, e.g. 'Select the file to open'. Optional."},
                    "must_exist": {
                        "type": "boolean",
                        "description": "True (default) for picking an existing file to open. False for a save/new-file dialog."
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ask_user_approval",
            "description": (
                "Pop up an Approve / Decline GUI dialog with two buttons. Use before "
                "anything the user should explicitly sign off on — deleting or "
                "overwriting files, sending a message on their behalf, spending money, "
                "running a risky or irreversible command. Blocks until the user clicks "
                "a button. Returns 'APPROVED' or 'DECLINED'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "Short, bold headline of what's being approved, e.g. 'Delete 12 files in Downloads?'"},
                    "details": {"type": "string", "description": "Optional extra context/detail shown below the headline."}
                },
                "required": ["message"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ask_user_choice",
            "description": (
                "Pop up a multiple-choice GUI dialog: your question plus up to 4 "
                "options you define as buttons, and (by default) a 5th free-text box "
                "so the user can type something else. Use this to disambiguate what "
                "the user wants with a tap instead of back-and-forth text. Blocks "
                "until the user picks a button or submits custom text."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string", "description": "The question shown at the top of the dialog."},
                    "choice_1": {"type": "string", "description": "First option button label."},
                    "choice_2": {"type": "string", "description": "Second option button label. Optional."},
                    "choice_3": {"type": "string", "description": "Third option button label. Optional."},
                    "choice_4": {"type": "string", "description": "Fourth option button label. Optional."},
                    "allow_custom": {
                        "type": "boolean",
                        "description": "Whether to show a free-text 'Other...' box in addition to the buttons. Default true."
                    }
                },
                "required": ["question", "choice_1"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_pdf_source",
            "description": (
                "Register a PDF as a source for Explain Mode: just records its path, "
                "title, and page count (no automatic structure detection). After adding, "
                "the user must manually tag heading lines by opening the PDF Heading "
                "Tagger window from the Source tab (clicking real lines of text in the "
                "actual PDF and assigning each a heading level), then pick which of "
                "those tagged levels count as 'part' boundaries (set_pdf_source_part_levels) "
                "before Explain Mode can split it into parts."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "pdf_path": {"type": "string", "description": "Absolute path to the PDF file."},
                    "description": {"type": "string", "description": "Optional one-line description of the source."}
                },
                "required": ["pdf_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_pdf_sources",
            "description": "List every registered PDF source name. Follow up with list_pdf_source_parts(name) before explaining one.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_pdf_source_parts",
            "description": (
                "List the 'parts' a PDF source has been split into, based on the heading "
                "level(s) the user selected for it from the Source tab (a ONE-TIME choice "
                "per source, not per heading). Returns a numbered IDX | LEVEL | PAGE | HEADING "
                "table. Follow up with explain_pdf_source_part(name, part_index) to actually "
                "walk through and explain a part — always go in order, starting at index 0, "
                "so every part (and therefore every line of the source) gets covered."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Source name, from list_pdf_sources()."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "explain_pdf_source_part",
            "description": (
                "Fetch ONE part of a PDF source (by index from list_pdf_source_parts) with its "
                "full paragraph text, to actually explain to the user. The returned block tells "
                "you exactly which part number you're on and how many remain — treat that as the "
                "authoritative scope for this turn: explain everything in the returned part fully, "
                "do not skip or summarize away any of it, and do not explain content from other "
                "parts. Call again with the next index to continue until every part is covered."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Source name, from list_pdf_sources()."},
                    "part_index": {"type": "integer", "description": "0-based part index, from list_pdf_source_parts()."}
                },
                "required": ["name", "part_index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "explain_pdf_source_page",
            "description": (
                "Page-by-Page counterpart to explain_pdf_source_part. Fetch the FULL "
                "text of a PDF source (with '[--- PAGE N ---]' markers) plus a marker "
                "telling you exactly which raw PDF page number to explain right now. "
                "Needs NO heading tagging or part-level selection at all -- unlike "
                "explain_pdf_source_part, this works immediately on any registered "
                "source since page numbers are inherent to the PDF. Explain ONLY the "
                "named page; a little forward bleed into the next page (finishing a "
                "sentence/paragraph that spans the boundary) or leaving a small amount "
                "for next time is fine, but do not drift further than that. Call again "
                "with the next page number to continue until every page is covered."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Source name, from list_pdf_sources()."},
                    "page_number": {"type": "integer", "description": "1-based page number to explain."}
                },
                "required": ["name", "page_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_pdf_source_part_levels",
            "description": (
                "Set which heading level(s) act as 'part' boundaries for a PDF source — a "
                "ONE-TIME choice for the whole source (not repeated per heading). Normally set "
                "by the user from the GUI's Source tab checkboxes; only call this yourself if the "
                "user explicitly tells you which levels to use in chat instead. Where levels are "
                "nested (e.g. [1,3] selected), the active part at any point is always the deepest "
                "selected level for that stretch of text."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Source name, from list_pdf_sources()."},
                    "levels": {
                        "type": "array", "items": {"type": "integer"},
                        "description": "Heading levels to treat as part boundaries, e.g. [1, 2]."
                    }
                },
                "required": ["name", "levels"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_native_tools",
            "description": (
                "List every built-in Midum tool by name + one-line description "
                "ONLY — not full parameter schemas. Follow up with "
                "show_native_tool_schema(tool_name) to get the exact arguments a "
                "tool expects before calling it. Mainly useful when you were not "
                "given the full native tool catalogue up front."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "show_native_tool_schema",
            "description": (
                "Show the full JSON parameter schema for ONE native Midum tool. "
                "Call list_native_tools() first to get the tool's index or exact "
                "name, then call this right before using it so you know the exact "
                "arguments shape to send."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tool_name": {
                        "type": "string",
                        "description": "Tool index (e.g. '0') or exact name, from list_native_tools()."
                    }
                },
                "required": ["tool_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "start_action_loop",
            "description": (
                "Enter CONTINUOUS ACTION LOOP mode: from this call on, keep calling "
                "tools -- and say() in between to narrate progress out loud -- back "
                "to back, WITHOUT ending your turn with a plain-text reply, until "
                "the goal is done. This works the same way in voice mode: you do not "
                "need to wait for the user to speak again between tool calls; you can "
                "keep acting and narrating with say() continuously. "
                "Call this FIRST, before your first working tool call, for almost every "
                "real task -- anything where you expect 2 or more tool calls (creating or "
                "editing files, running commands, multi-source research, operating apps or "
                "the browser, organizing, fixing, building, setting things up). Skip it only "
                "for ordinary conversation, answers from knowledge, or a single simple tool "
                "call. One loop covers the whole request; don't start a new one per sub-step. "
                "\n\n"
                "Call stop_action_loop(reason) the MOMENT the goal is complete, you "
                "hit a blocker only the user can resolve, or the user asks you to "
                "stop -- and call it BEFORE writing your final reply. Never leave the "
                "loop running once there's nothing productive left to do."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "goal": {
                        "type": "string",
                        "description": "Short description of what this loop is working toward, e.g. 'organize Downloads folder'."
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stop_action_loop",
            "description": (
                "Exit continuous action-loop mode started by start_action_loop. "
                "Call this as soon as the loop's goal is finished (after verifying the "
                "result), blocked on something only the user can resolve, or the user asks "
                "you to stop -- and call it BEFORE writing your final reply. "
                "After this, a normal plain-text reply ends your turn again."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {
                        "type": "string",
                        "description": "Why the loop is stopping, e.g. 'goal complete' or 'need user input'."
                    }
                },
                "required": [],
            },
        },
    },
    # ── MULTI-AGENT (Supervisor / sub-agents) ──────────────────────────────────
    # The Supervisor is always the currently selected PRIMARY TEXT model (never
    # the voice model). Sub-agents are persistent worker threads, each running
    # its own Action Loop through the same orchestration.process_chat_turn engine.
    {
        "type": "function",
        "function": {
            "name": "start_agent",
            "description": (
                "Spawn a new sub-agent as the Supervisor. The agent starts an idle "
                "Action-Loop worker thread immediately (with its own tool access, "
                "identical to yours) and waits for work — give it tasks afterward "
                "with send_agent_task. If persistence=true, the agent's definition "
                "(role/name/description/personality/model/provider) is saved to disk "
                "so it can be brought back later with resume_agent even after a "
                "restart — its conversation history is not preserved across restarts, "
                "only its identity/config."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "role": {
                        "type": "string",
                        "description": "The agent's role, one word to one line, e.g. 'Researcher' or 'File organizer'."
                    },
                    "name": {
                        "type": "string",
                        "description": "A short unique name to identify and address this agent by, e.g. 'Scout'."
                    },
                    "description": {
                        "type": "string",
                        "description": "What this agent is for, in detail — its purpose and scope."
                    },
                    "personality": {
                        "type": "string",
                        "description": "How the agent should act/behave/talk while working — its personality and tone."
                    },
                    "persistence": {
                        "type": "boolean",
                        "description": "If true, save this agent's definition to disk so resume_agent can bring it back later. Default false."
                    },
                    "model": {
                        "type": "string",
                        "description": "Model ID for this agent's brain. Default 'gemini-3.5-flash-lite'."
                    },
                    "provider": {
                        "type": "string",
                        "description": "Provider for this agent's brain (e.g. 'gemini_api', 'openrouter', 'groq'). Default 'gemini_api'."
                    },
                    "knowledge_bases": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "Optional: names of MD Knowledge Bases (saved from the Knowledge tab — "
                            "see list_domain_knowledge) to attach to this agent. Their full current "
                            "content is given to the agent fresh on every task it runs, never stored "
                            "in its conversation history, so it does not compound over time. Use "
                            "attach_agent_knowledge to change this later."
                        )
                    },
                    "skills": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "Optional: names of MD Skill files (saved from the Skills tab — see "
                            "list_domain_skills) to attach to this agent. Their full current content "
                            "is given to the agent fresh on every task it runs, never stored in its "
                            "conversation history, so it does not compound over time. Use "
                            "attach_agent_skills to change this later."
                        )
                    }
                },
                "required": ["role", "name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "attach_agent_knowledge",
            "description": (
                "Attach one or more MD Knowledge Bases (saved from the Knowledge tab — see "
                "list_domain_knowledge for available names) to a sub-agent, REPLACING any "
                "previously attached ones. The full current content of each is given to the "
                "agent fresh on every task it works from now on — it is re-read from disk each "
                "time and never written into the agent's own conversation history, so it cannot "
                "compound or grow stale across many tasks. Pass an empty list to detach all "
                "knowledge bases. Works on a running agent or a dormant persisted one."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name, from start_agent or list_agents."},
                    "knowledge_bases": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Knowledge base names (without .md), from list_domain_knowledge. Empty list detaches all."
                    }
                },
                "required": ["name", "knowledge_bases"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_agent_knowledge",
            "description": "List the MD Knowledge Base(s) currently attached to a sub-agent (running or dormant).",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name, from start_agent or list_agents."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "attach_agent_skills",
            "description": (
                "Attach one or more MD Skill files (saved from the Skills tab — see "
                "list_domain_skills for available names) to a sub-agent, REPLACING any "
                "previously attached ones. The full current content of each is given to the "
                "agent fresh on every task it works from now on — it is re-read from disk each "
                "time and never written into the agent's own conversation history, so it cannot "
                "compound or grow stale across many tasks. Pass an empty list to detach all "
                "skills. Works on a running agent or a dormant persisted one."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name, from start_agent or list_agents."},
                    "skills": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Skill names (without .md), from list_domain_skills. Empty list detaches all."
                    }
                },
                "required": ["name", "skills"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_agent_skills",
            "description": "List the MD Skill(s) currently attached to a sub-agent (running or dormant).",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name, from start_agent or list_agents."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_agent_task",
            "description": (
                "Queue a task for a running sub-agent. The agent works it inside its "
                "own Action Loop on its OWN thread, IN THE BACKGROUND — this call "
                "returns immediately, BEFORE the agent has done any work. It is NOT "
                "synchronous and the task is NOT done when this returns. "
                "Real sub-agent tasks take real time — roughly 20 seconds to several "
                "minutes depending on complexity, since the agent runs its own "
                "multi-step tool-calling loop rather than replying instantly. "
                "You will be told AUTOMATICALLY, in your own context, the moment this "
                "agent's Action Loop stops and its report is ready — you do NOT need "
                "to call get_agent_report or otherwise check in to find out when it's "
                "done. Just continue with other work (or end your turn) after queuing this."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name, from start_agent or list_agents."},
                    "task": {"type": "string", "description": "The complete, self-contained task to hand off to this agent."}
                },
                "required": ["name", "task"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_agent_report",
            "description": (
                "Check a sub-agent's current status (idle/running/stopped), queued "
                "task count, and its most recent final report. You normally do NOT "
                "need to call this — the moment an agent finishes a task, its report "
                "is pushed automatically into your own context, so you'll already know "
                "without checking. Only use this to re-check an old report, inspect "
                "status for some other reason, or if you suspect a notification was "
                "missed. If status is 'running', the agent has NOT finished yet — this "
                "is expected, not a failure."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name, from start_agent or list_agents."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_agents",
            "description": "List every currently running sub-agent (role, status, brain, persistence) plus any persisted-but-dormant agents that can be brought back with resume_agent.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stop_agent",
            "description": (
                "Stop a running sub-agent's Action Loop worker. If it's mid-task, it "
                "finishes that task first, then shuts its thread down. A persisted "
                "(persistence=true) agent's saved definition is kept on disk — bring it "
                "back later with resume_agent — unless you also call forget_agent."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name to stop."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "resume_agent",
            "description": "Reactivate a persisted (persistence=true) agent that isn't currently running, using its saved role/name/description/personality/model/provider. Starts fresh (no old conversation history).",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name, from list_agents' dormant list."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "forget_agent",
            "description": "Stop (if running) and permanently delete a sub-agent's persisted definition from disk.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The agent's name to forget."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_agent_task_to_supervisor",
            "description": (
                "VOICE MODE tool. Call this when the user gives a spoken command about "
                "sub-agents — spawning one, giving one a task, checking on one, stopping "
                "one, listing them, etc. This hands the raw instruction to the SUPERVISOR "
                "(Midum's current primary TEXT model, NEVER the voice model itself), which "
                "has the actual agent-management tools (start_agent, send_agent_task, "
                "stop_agent, resume_agent, list_agents, get_agent_report, forget_agent) and "
                "carries the request out, then returns a short summary for you to speak "
                "back to the user. Do not try to manage agents yourself — always route "
                "through this tool in voice mode."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "instruction": {"type": "string", "description": "The user's agent-related request, in plain language."}
                },
                "required": ["instruction"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "tell_supervisor_to_inform_user",
            "description": (
                "SUB-AGENT TOOL. Send the Supervisor a message RIGHT NOW so it can "
                "pass it on to the user mid-task -- a status update, an important "
                "finding, a question only the user can answer, a heads-up something "
                "looks wrong -- WITHOUT waiting until you finish and give your final "
                "report. Your final report only reaches the Supervisor once, at the "
                "very end of your task; this can be called as many times as needed "
                "during a long-running task to keep the Supervisor (and, through it, "
                "the user) in the loop. Only usable by a sub-agent from inside its own "
                "task -- calling it as the Supervisor itself does nothing, since the "
                "Supervisor has no supervisor above it."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "The message to relay to the Supervisor, for it to pass on to the user."
                    }
                },
                "required": ["message"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_render_code",
            "description": (
                "Open (or completely replace the contents of) the Render Surface -- "
                "a panel pinned to the RIGHT HALF of the screen -- with a full HTML "
                "document you write. Use this to SHOW the user something visual "
                "instead of describing it in chat: a dashboard built from data you "
                "just gathered, a gallery of images, a chart, a small interactive "
                "tool, a formatted report -- anything. Opening it disables every "
                "other openable panel (top tabs, Log/Parameters) except the sidebar, "
                "so it can't get knocked off-screen. The code renders inside a "
                "sandboxed iframe and is held only in memory -- it is never written "
                "to the user's disk. Calling this again while already open replaces "
                "everything; for a small incremental change to what's already "
                "showing, prefer edit_render_code instead."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": (
                            "A complete, self-contained HTML document -- inline "
                            "<style> and <script> tags are fine and expected, there "
                            "is no separate CSS/JS upload."
                        )
                    },
                    "title": {
                        "type": "string",
                        "description": "Optional short label shown in the panel's header bar."
                    }
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_render_code",
            "description": (
                "Make a targeted edit to the HTML/CSS/JS currently showing in the "
                "Render Surface, without resending the whole document. Requires the "
                "surface to already be open (write_render_code first). old_code must "
                "be an EXACT, character-for-character, UNIQUE substring of what you "
                "last wrote -- it gets replaced with new_code. Errors (with no "
                "change made) if old_code isn't found, or matches more than once. "
                "For a large-scale change, calling write_render_code again with the "
                "full new document is often simpler and more reliable."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "old_code": {
                        "type": "string",
                        "description": "Exact, unique snippet to find in the currently rendered code."
                    },
                    "new_code": {
                        "type": "string",
                        "description": "Text to replace it with."
                    }
                },
                "required": ["old_code", "new_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "close_render_surface",
            "description": (
                "Close the Render Surface panel and discard the HTML/CSS/JS it was "
                "showing -- it only ever lived in memory, so there's nothing to "
                "clean up on disk. Every other panel goes back to being usable "
                "normally. The user can also close it themselves at any time with "
                "the panel's own ✕ button."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_render_surface",
            "description": (
                "Save a snapshot of the CURRENTLY OPEN Render Surface -- its HTML/CSS/JS "
                "and title, exactly as they are right now -- to disk under `name`, so it "
                "can be brought back up later with load_render_surface(name), even in a "
                "future session or after the app restarts. Unlike the live surface itself "
                "(RAM-only, wiped on close), a saved one persists. Requires a Render "
                "Surface to already be open (write_render_code first). Saving again under "
                "a name that already exists OVERWRITES the previous save."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Short name to save this surface under, e.g. 'sales_dashboard'."
                    }
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_saved_render_surfaces",
            "description": (
                "List every Render Surface previously saved with save_render_surface, by "
                "name, with its title and when it was saved. Follow up with "
                "load_render_surface(name) to bring one back up, or "
                "delete_saved_render_surface(name) to remove one."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "load_render_surface",
            "description": (
                "Open the Render Surface using a previously SAVED snapshot (see "
                "save_render_surface / list_saved_render_surfaces) -- same effect as "
                "write_render_code, just pulling the HTML/title from disk instead of "
                "writing it out fresh. Completely replaces whatever is currently showing "
                "in the surface. Call list_saved_render_surfaces() first if unsure of the "
                "exact saved name."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Exact saved name, from list_saved_render_surfaces()."
                    }
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "webapi_fetch",
            "description": (
                "Make a direct HTTP request to an external web API and return the "
                "response as text. Callable by the model directly, or from inside a "
                "Render Surface via `await midum.call(\"webapi_fetch\", {url, method, "
                "headers, body})` -- the sandboxed Render Surface iframe has no fetch() "
                "access to arbitrary origins itself, so this is its path to calling "
                "any REST/JSON API on the open internet."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Full URL to request. https:// added automatically if missing."},
                    "method": {"type": "string", "description": "HTTP method, default 'GET'."},
                    "headers": {"type": "object", "description": "Optional header name/value pairs."},
                    "body": {"type": "string", "description": "Optional raw request body (JSON-encode yourself first). Ignored for GET/HEAD."},
                    "timeout": {"type": "integer", "description": "Max seconds to wait. Default 20, hard cap 60."}
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stream_asset",
            "description": (
                "Read a local file and return it as a base64 data URI, ready to drop "
                "into an <img src>, CSS background, or <audio>/<video> tag inside a "
                "Render Surface. Callable from inside a surface via "
                "`await midum.call(\"stream_asset\", {path})` -- the sandboxed iframe "
                "cannot read the user's disk itself. Use search_assets first if you "
                "don't already know the exact path. Capped at 15MB."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute path to the local file to stream in."}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_assets",
            "description": (
                "Search for asset files (images, audio, video, small text/JSON/PDF) by "
                "filename substring across saved render surfaces, generated_images, and "
                "app_maps under storage/. Callable from inside a Render Surface via "
                "`await midum.call(\"search_assets\", {query})`, or by the model directly. "
                "Follow up with stream_asset(path) to pull a match into the surface."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Filename substring to search for, case-insensitive."}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_web_assets",
            "description": (
                "Search the open web for images matching `query` (DuckDuckGo image "
                "search, no API key needed) and return a numbered list of direct image "
                "URLs, thumbnails, sources, and dimensions. Callable from inside a "
                "Render Surface via `await midum.call(\"search_web_assets\", {query})`, "
                "or by the model directly. Web counterpart to search_assets (which only "
                "looks at files already on disk). Follow up with stream_web_asset(url) "
                "to pull a chosen result's bytes in as a data URI."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Image search query."},
                    "count": {"type": "integer", "description": "How many results to return. Default 8, max 20."}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stream_web_asset",
            "description": (
                "Fetch an asset (image, audio, video, PDF) from a remote URL and return "
                "it as a base64 data URI, ready to drop into an <img src>, CSS "
                "background, or <audio>/<video> tag inside a Render Surface. Callable "
                "from inside a surface via `await midum.call(\"stream_web_asset\", "
                "{url})` -- the sandboxed iframe cannot fetch() cross-origin resources "
                "itself. Pair with search_web_assets(query) when you don't already have "
                "a URL. Capped at 15MB."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Full URL of the remote asset. https:// added automatically if missing."},
                    "timeout": {"type": "integer", "description": "Max seconds to wait. Default 20, hard cap 60."}
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_saved_render_surface",
            "description": (
                "Permanently delete a saved Render Surface by name (see "
                "list_saved_render_surfaces). Does not affect a surface currently open "
                "on screen -- only the saved copy on disk."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Exact saved name, from list_saved_render_surfaces()."
                    }
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "show_ambient_surface",
            "description": (
                "Show an AMBIENT SURFACE: a small rounded-rectangle widget, written in "
                "HTML+CSS+JS exactly like a Render Surface, that floats OVER the user's "
                "current screen (on top of whatever app they're using) instead of "
                "living inside the Midum window. Use it for quick, in-context help "
                "tied to what's on screen -- explaining an error or a UI element right "
                "next to it, annotating/translating some visible text, a timer or "
                "checklist that should stay visible while they work elsewhere. "
                "YOU choose where it appears and how big it is: x, y (top-left corner) "
                "and width, height are CANVAS coordinates -- the same 1024px-wide grid "
                "as fallback_view_screen / fallback_click_grid / fallback_find_text, so "
                "read a position off a screenshot and use it directly (place the "
                "widget beside the thing it explains, not on top of it). Pass "
                "coordinate_space='screen' for raw screen pixels. The host draws the "
                "well-rounded card, its thin border, and a circular close (x) button "
                "just outside the top-right rounded corner -- do NOT draw your own "
                "close button or rounded outer frame; just fill the box (html/body "
                "margin:0, height:100%, designed for the exact width x height you "
                "pick; the corners are clipped for you). The card is white by default; "
                "set `background` or style <body> for a dark/tinted look. The code runs "
                "in a sandboxed iframe: it can `await midum.call(name, args)` to run "
                "any Midum tool/MCP tool/Flow, `midum.close()` to dismiss itself, and "
                "`parent.postMessage(data, '*')` to send input back to you as a new "
                "chat turn prefixed '[Ambient Surface input: <id>]'. By default it "
                "never steals keyboard focus and is hidden from your own screenshots. "
                "Keep widgets compact and glanceable; for big/long-lived UIs use "
                "write_render_code instead. Reusing a surface_id replaces that widget; "
                "up to 8 can be open at once. Prefer edit_ambient_surface / "
                "move_ambient_surface for small changes."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": (
                            "A complete, self-contained HTML document (inline <style>/<script> "
                            "fine). Design it for exactly width x height; it is clipped to the "
                            "rounded card."
                        )
                    },
                    "x": {"type": ["integer", "string"], "description": "Left edge of the widget (canvas coordinates by default). Or an anchor: 'left', 'center' or 'right' to snap to that screen edge exactly (e.g. x='right' = flush against the right edge) -- use anchors for corners/edges instead of guessing the screen size."},
                    "y": {"type": ["integer", "string"], "description": "Top edge of the widget (canvas coordinates by default). Or an anchor: 'top', 'center' or 'bottom' to snap to that screen edge exactly. x='right' + y='top' = the extreme top-right corner."},
                    "width": {"type": "integer", "description": "Widget width (canvas units by default; ~1024 = full screen width). Minimum is roughly 80x60 real pixels."},
                    "height": {"type": "integer", "description": "Widget height (canvas units by default)."},
                    "surface_id": {
                        "type": "string",
                        "description": "Optional short name (letters/digits/_/-) to refer to this widget later. Reusing an id replaces that widget. Auto-assigned if omitted."
                    },
                    "title": {"type": "string", "description": "Optional label shown only in list_ambient_surfaces (not drawn on the widget)."},
                    "corner_radius": {
                        "type": "integer",
                        "description": "Corner radius in CSS px. Default 48; values under 40 are raised to 40 so the close button stays usable."
                    },
                    "background": {
                        "type": "string",
                        "description": "CSS colour for the card behind your content, e.g. '#111827' or 'rgba(20,20,30,.92)'. Default white."
                    },
                    "coordinate_space": {
                        "type": "string",
                        "enum": ["canvas", "screen"],
                        "description": "'canvas' (default): the screenshot grid space. 'screen': raw physical screen pixels."
                    },
                    "focusable": {
                        "type": "boolean",
                        "description": "Default false: never steals keyboard focus from the user's app. Set true only if the widget has text inputs the user must type into."
                    },
                    "capture_visible": {
                        "type": "boolean",
                        "description": "Default false: widget is excluded from screenshots/OCR/screen-share so your own fallback_view_screen doesn't see it. Set true to make it capturable."
                    },
                    "auto_close_seconds": {
                        "type": "integer",
                        "description": "If > 0, the widget dismisses itself after this many seconds (good for transient hints)."
                    }
                },
                "required": ["code", "x", "y", "width", "height"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_ambient_surface",
            "description": (
                "Make a targeted edit to the HTML/CSS/JS of an already-open Ambient "
                "Surface without resending the whole document; it re-renders in place "
                "at the same position and size. old_code must be an EXACT, "
                "character-for-character, UNIQUE substring of what you last wrote for "
                "that widget. Errors (no change) if it isn't found or matches more than "
                "once. surface_id may be omitted only when exactly one widget is open. "
                "For a large change, call show_ambient_surface again with the same id."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "old_code": {"type": "string", "description": "Exact, unique snippet to find in the widget's current code."},
                    "new_code": {"type": "string", "description": "Text to replace it with."},
                    "surface_id": {"type": "string", "description": "Which widget to edit (optional if only one is open)."}
                },
                "required": ["old_code", "new_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "move_ambient_surface",
            "description": (
                "Reposition and/or resize an open Ambient Surface without touching its "
                "content -- e.g. slide it next to a different element, or shrink it. "
                "The widget GLIDES smoothly to the new spot (ease-in-out, ~450 ms by "
                "default) instead of teleporting; the call returns once it arrives. "
                "Pass only the values you want to change (any of x, y, width, height); "
                "the rest stay as they are. Same coordinate rules as "
                "show_ambient_surface (canvas coordinates by default). surface_id may "
                "be omitted only when exactly one widget is open."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "surface_id": {"type": "string", "description": "Which widget to move (optional if only one is open)."},
                    "x": {"type": ["integer", "string"], "description": "New left edge, or an anchor: 'left' / 'center' / 'right' (snaps exactly to that screen edge)."},
                    "y": {"type": ["integer", "string"], "description": "New top edge, or an anchor: 'top' / 'center' / 'bottom' (snaps exactly to that screen edge). x='right' + y='top' = extreme top-right corner."},
                    "width": {"type": "integer", "description": "New width."},
                    "height": {"type": "integer", "description": "New height."},
                    "duration_ms": {
                        "type": "integer",
                        "description": "Glide duration in milliseconds. Default 450, max 3000; 0 = jump instantly."
                    },
                    "coordinate_space": {
                        "type": "string",
                        "enum": ["canvas", "screen"],
                        "description": "'canvas' (default) or raw 'screen' pixels."
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "close_ambient_surface",
            "description": (
                "Dismiss an Ambient Surface and discard its code (memory only, nothing "
                "on disk). Pass surface_id to close that one, 'all' to close every open "
                "Ambient Surface, or omit it to close the most recently opened one. The "
                "user can also dismiss any widget with its own close (x) button, so an "
                "unknown id usually just means it's already gone."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "surface_id": {"type": "string", "description": "Widget id, 'all', or omit for the most recent."}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_ambient_surfaces",
            "description": (
                "List every Ambient Surface currently on screen: id, title, position and "
                "size (canvas + screen pixels), code size, and any the user recently "
                "dismissed. Check this before editing/moving/closing one, since the user "
                "may have closed some."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_ambient_surface",
            "description": (
                "Save a snapshot of an OPEN Ambient Surface -- its HTML/CSS/JS, title, look, "
                "and its current position and size -- to disk under `name`, so it can be "
                "brought back later with load_ambient_surface(name), even in a future "
                "session or after the app restarts. Unlike the live widget (memory only, "
                "gone once dismissed), a saved one persists. The live widget stays open. "
                "Saving under an existing name OVERWRITES it. surface_id picks which "
                "widget; it may be omitted only when exactly one is open."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Name to save it under (letters, digits, spaces, _ or -)."},
                    "surface_id": {"type": "string", "description": "Which open widget to save (optional if only one is open)."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_saved_ambient_surfaces",
            "description": (
                "List every Ambient Surface previously saved with save_ambient_surface (by "
                "you or anyone), by name, with its title, size and when it was saved. "
                "Follow up with load_ambient_surface(name) to put one back on screen, or "
                "delete_saved_ambient_surface(name) to remove one."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "load_ambient_surface",
            "description": (
                "Put a previously SAVED Ambient Surface back on screen -- same effect as "
                "show_ambient_surface, but the code, look, position and size come from "
                "disk, so nothing needs regenerating. By default it reopens exactly where "
                "and how big it was saved; pass any of x, y, width, height to override "
                "just those (canvas coordinates by default). surface_id sets the id of the "
                "opened widget (defaults to the saved name; an already-open id is "
                "replaced). Call list_saved_ambient_surfaces() first if unsure of the name."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Exact saved name, from list_saved_ambient_surfaces()."},
                    "surface_id": {"type": "string", "description": "Optional id for the opened widget."},
                    "x": {"type": "integer", "description": "Override the left edge."},
                    "y": {"type": "integer", "description": "Override the top edge."},
                    "width": {"type": "integer", "description": "Override the width."},
                    "height": {"type": "integer", "description": "Override the height."},
                    "coordinate_space": {
                        "type": "string",
                        "enum": ["canvas", "screen"],
                        "description": "Space for any overrides. 'canvas' (default) or raw 'screen' pixels."
                    }
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_saved_ambient_surface",
            "description": (
                "Permanently delete a saved Ambient Surface by name (see "
                "list_saved_ambient_surfaces). Does not affect a widget currently on "
                "screen -- only the saved copy on disk."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Exact saved name, from list_saved_ambient_surfaces()."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "show_chat_surface",
            "description": (
                "Put an interactive/visual block DIRECTLY INTO THE CHAT, right where you are in "
                "the conversation, between your sentences -- a CHAT SURFACE. Same HTML+CSS+JS "
                "sandbox and tool access as a Render Surface (`await midum.call(name, args)` "
                "runs any Midum tool/MCP tool/Flow; `parent.postMessage(data, '*')` sends input "
                "back to you as a new chat turn prefixed '[Chat Surface input: <id>]'; "
                "`midum.close()` dismisses it), but it lives IN the transcript and is saved with "
                "the chat. USE IT SPARINGLY -- plain text is the default, and this is the exception. "
                "Build one only when the user asks for something visual/interactive, or the content "
                "is genuinely much clearer seen or touched than read: a real data set to chart or "
                "compare (roughly 8+ values), a live calculator/converter/timer, a multi-field form "
                "or a pick among 3+ options that is easier to click than type, a layout/diagram/palette "
                "the user must see. Do NOT use it to answer ordinary questions, explain things, give "
                "short lists, a few figures, status updates or work summaries, or anything two or "
                "three sentences cover. At most one per reply unless asked. WIDTH is fixed to the chat text column (design for a fluid ~300-730px "
                "block). Height AUTO-FITS the content up to max_height (default 640px) unless you "
                "pass `height`; in auto-fit mode do not use 100vh / height:100% on the root. The "
                "page receives the app theme as CSS variables on a transparent body: use "
                "var(--text), var(--subtext), var(--muted), var(--accent), var(--border2), "
                "var(--surface2) for inner cards/buttons, var(--green)/var(--red)/var(--yellow), "
                "and size text with var(--chat-fs) -- never hard-code a white/black page "
                "background. Reusing a surface_id replaces that block in place. Prefer "
                "edit_chat_surface for small changes. Use a Render Surface only for a big "
                "workspace the user will stay in, an Ambient Surface only for something that must "
                "float over another app."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": (
                            "A complete, self-contained HTML document (inline <style>/<script> "
                            "fine). Fluid width; compact; uses the theme CSS variables."
                        )
                    },
                    "surface_id": {
                        "type": "string",
                        "description": "Optional short name (letters/digits/_/-) to refer to this block later. Reusing an id replaces that block in place. Auto-assigned if omitted."
                    },
                    "title": {"type": "string", "description": "Optional label shown only in list_chat_surfaces (not drawn)."},
                    "height": {
                        "type": "integer",
                        "description": "Optional fixed height in CSS px (60-1400). Omit to auto-fit the content (recommended)."
                    },
                    "max_height": {
                        "type": "integer",
                        "description": "Cap for auto-fit height in CSS px (default 640). Taller content scrolls inside the block."
                    },
                    "frame": {
                        "type": "boolean",
                        "description": "Default true: thin rounded border + soft card background. False: no chrome; the content sits in the chat like text."
                    },
                    "background": {
                        "type": "string",
                        "description": "Optional CSS colour for the card behind your content, e.g. '#111827'. Default: the theme's surface colour (transparent if frame=false)."
                    }
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_chat_surface",
            "description": (
                "Make a targeted edit to the HTML/CSS/JS of a Chat Surface already in the chat "
                "without resending the whole document. old_code must be an EXACT, UNIQUE substring "
                "of what you last wrote for that block; it is replaced with new_code and the block "
                "re-renders in place. If it doesn't match (or matches more than once) nothing "
                "changes and you get an error. surface_id may be omitted only when exactly one "
                "Chat Surface is open. For a large change, call show_chat_surface again with the "
                "same id and the full new document."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "old_code": {"type": "string", "description": "Exact, unique substring of the block's current code."},
                    "new_code": {"type": "string", "description": "Replacement text."},
                    "surface_id": {"type": "string", "description": "Which Chat Surface to edit (optional if only one is open)."}
                },
                "required": ["old_code", "new_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "close_chat_surface",
            "description": (
                "Remove a Chat Surface from the conversation and discard its code. Pass a "
                "surface_id to close that one, 'all' to close every open Chat Surface in this "
                "chat, or omit it to close the most recent one. Use it to stop a running "
                "timer/animation or tidy away a block that has served its purpose. The user can "
                "also dismiss any block with the x shown on hover."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "surface_id": {"type": "string", "description": "Id to close, 'all', or omit for the most recent."}
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_chat_surfaces",
            "description": (
                "List every Chat Surface currently open in this chat: id, title, sizing mode, "
                "and code size. Use it to check what is still in the conversation (the user may "
                "have dismissed some) before editing or closing one."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_dynamic_background",
            "description": (
                "Create a Dynamic Background: an animated backdrop for the ENTIRE Midum app, "
                "written as ONE self-contained HTML+CSS+JS document in `code`. It goes live "
                "immediately (replacing the active dynamic background) at the very bottom of "
                "the app's layers -- directly above the static background image, beneath the "
                "ambient blobs and every pane/button/message. Decorative only: it never "
                "receives clicks. Make the document fill the viewport (html,body{margin:0;"
                "width:100%;height:100%;overflow:hidden}) and paint everything yourself "
                "(canvas, CSS keyframes, inline SVG, WebGL). It is shown at the app window's "
                "size and follows resizes, so size canvases from window.innerWidth/innerHeight "
                "and handle 'resize'. It runs continuously behind the whole UI, so keep it "
                "cheap (requestAnimationFrame/CSS animation, modest particle counts) and use "
                "calm, low-contrast colours so the foreground stays readable. Inline everything "
                "(no external resources); the iframe is sandboxed (scripts only, no midum.call "
                "bridge). This only creates and previews it -- call save_dynamic_background to "
                "keep it. There is no tool to switch to a saved one: the user chooses from "
                "their saved Dynamic Backgrounds via the sidebar's 'Dynamic Backgrounds' button."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "A complete, self-contained HTML document (inline <style>/<script> allowed) that fills the viewport."},
                    "title": {"type": "string", "description": "Optional short human-readable label shown in the picker."}
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_dynamic_background",
            "description": (
                "Edit the Dynamic Background that is CURRENTLY showing, in place, using exact-text "
                "replacements -- much cheaper than resending the whole document with "
                "create_dynamic_background for a tweak (a colour, speed, particle count, one extra "
                "effect). The edited version goes live immediately. `edits` is a list of "
                "{old, new, replace_all?}: `old` must match the live document EXACTLY (whitespace and "
                "indentation included) and occur once unless replace_all is true; `new` replaces it "
                "(empty string deletes). Edits apply in order, each seeing the previous result, and the "
                "call is all-or-nothing -- if any edit fails nothing changes and the error names it. "
                "Requires an active dynamic background. It never alters saved copies on disk: to keep "
                "the change call save_dynamic_background again (same name overwrites). Use "
                "create_dynamic_background instead for a rewrite or when you no longer have the "
                "document's text."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "edits": {
                        "type": "array",
                        "description": "Replacements to apply in order.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "old": {"type": "string", "description": "Exact text to find in the live document (must be unique unless replace_all)."},
                                "new": {"type": "string", "description": "Replacement text (empty string deletes)."},
                                "replace_all": {"type": "boolean", "description": "Replace every occurrence instead of requiring a unique match. Default false."}
                            },
                            "required": ["old", "new"],
                        },
                    },
                    "title": {"type": "string", "description": "Optional new short label for it (shown in the picker)."}
                },
                "required": ["edits"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_dynamic_background",
            "description": (
                "Save the Dynamic Background that is CURRENTLY showing (its HTML/CSS/JS and "
                "title) to disk under `name`, so the user can pick it again later from the "
                "sidebar's 'Dynamic Backgrounds' button, even after a restart. The live "
                "background stays active; this only writes a copy. Saving under an existing "
                "name OVERWRITES it. Requires an active dynamic background "
                "(create_dynamic_background first). It only saves -- it never changes which "
                "background is active, and there is no tool to apply a saved one."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Name to save it under (letters, digits, spaces, _ or -)."}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "call_discord",
            "description": (
                "Join a Discord VOICE CHANNEL and hold a live, two-way SPOKEN conversation with "
                "whoever is in it -- the free alternative to a real phone call. NOTE: this does "
                "not ring anyone; it joins the configured voice channel immediately and starts "
                "talking, so the other person needs to already be in (or join) that channel. "
                "Returns immediately with a call_id once the bot has joined; the conversation "
                "proceeds asynchronously. Follow up with get_discord_call_status(call_id) or "
                "get_discord_call_transcript(call_id) to see how it's going, or "
                "end_discord_call(call_id) to leave early. Requires a Discord bot token "
                "configured in the secrets file (DISCORD_BOT_TOKEN)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "opening_message": {
                        "type": "string",
                        "description": "The first thing Midum says out loud once it joins the voice channel."
                    },
                    "objective": {
                        "type": "string",
                        "description": (
                            "What Midum is trying to accomplish in this conversation, e.g. "
                            "'Ask if tomorrow's 3pm appointment can move to Friday and confirm "
                            "whichever time works, then say goodbye.' Midum keeps the conversation "
                            "going naturally toward this goal until it's satisfied."
                        )
                    },
                    "channel_id": {
                        "type": "string",
                        "description": "Optional Discord voice channel ID to join. Defaults to DISCORD_DEFAULT_VOICE_CHANNEL_ID from secrets if omitted."
                    }
                },
                "required": ["opening_message"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_discord_call_status",
            "description": "Check the current status and the last few lines said in a Discord voice call started with call_discord().",
            "parameters": {
                "type": "object",
                "properties": {
                    "call_id": {"type": "string", "description": "The call_id returned by call_discord()."}
                },
                "required": ["call_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_discord_call_transcript",
            "description": "Return the FULL transcript so far of a Discord voice call started with call_discord(), including after it has ended.",
            "parameters": {
                "type": "object",
                "properties": {
                    "call_id": {"type": "string", "description": "The call_id returned by call_discord()."}
                },
                "required": ["call_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "end_discord_call",
            "description": "Leave the voice channel and end a Discord voice call started with call_discord().",
            "parameters": {
                "type": "object",
                "properties": {
                    "call_id": {"type": "string", "description": "The call_id returned by call_discord()."}
                },
                "required": ["call_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_discord_calls",
            "description": "List every Discord voice call session from this run (active and finished), most recent first.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_discord_sessions",
            "description": (
                "List every Discord TEXT CHAT session (DM or channel conversation) known "
                "this run, most recently active first -- id, which DM/channel it belongs "
                "to, message count, and how long ago it was last active. Use this to "
                "find the id of an old conversation to resume with 'session <id>' if it "
                "wasn't written down at the time. Separate from list_discord_calls(), "
                "which is for VOICE calls, not text sessions."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "discord_upload_file",
            "description": (
                "Upload a local file to the Discord conversation (DM or channel) this "
                "tool call is currently running inside of -- i.e. wherever the user's "
                "message that triggered this turn came from. Use whenever the user "
                "asks you to send/upload/share/attach a file in Discord. Only works "
                "while replying to a Discord TEXT message (not from the terminal/GUI, "
                "and not inside a Discord VOICE call, which has no text channel to "
                "upload into)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "ABSOLUTE path to the file to upload. The file must already exist on disk."
                    }
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_discord_servers",
            "description": (
                "List every Discord server (guild) Midum's bot is currently a member of, "
                "with their guild IDs and text channel names/IDs -- use this to find the "
                "channel_id/guild_id to pass to message_discord() when messaging a "
                "SPECIFIC server, especially when the bot is connected to more than one."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "message_discord",
            "description": (
                "Send a text message to a specific channel in a specific Discord server "
                "-- for proactively messaging out, not just replying to an incoming DM/"
                "channel message. Works across every server Midum's bot is a member of "
                "(use list_discord_servers() first if you don't already know the channel "
                "ID). Starts the Discord bot automatically if it isn't already running."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "The text to send."
                    },
                    "channel_id": {
                        "type": "string",
                        "description": "Numeric Discord text channel ID to send to. Either this or channel_name is required."
                    },
                    "channel_name": {
                        "type": "string",
                        "description": "Channel name (e.g. 'general') to look up if channel_id isn't known. Combine with guild_id to disambiguate across multiple servers."
                    },
                    "guild_id": {
                        "type": "string",
                        "description": "Optional numeric Discord server (guild) ID to scope a channel_name lookup to one particular server."
                    }
                },
                "required": ["message"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_discord_chat_history",
            "description": (
                "Fetch the last N messages actually posted in a Discord server's text "
                "channel (via Discord's own message history) -- use this when asked "
                "what's been said recently in a server, as opposed to Midum's own "
                "internal chat sessions (see list_discord_sessions)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "server": {
                        "type": "string",
                        "description": "Guild ID or server name to read from (see list_discord_servers())."
                    },
                    "length": {
                        "type": "integer",
                        "description": "How many of the most recent messages to return. Capped at 200."
                    },
                    "channel_name": {
                        "type": "string",
                        "description": "Optional text channel name (e.g. 'general'). Defaults to the server's default/first text channel."
                    }
                },
                "required": ["server", "length"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "start_discord_bot",
            "description": (
                "Start the Discord bot so it starts listening for and replying to DMs and "
                "server messages immediately, without needing to place a voice call first. "
                "Once running it answers any DM sent to it, and any message in a text channel "
                "of the same server as the configured voice channel, using Midum's full "
                "reasoning and tool-use pipeline -- a real chat interface to Midum over Discord."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_filesystem_mcp_policy",
            "description": (
                "Show the current Filesystem MCP folder-restriction policy: allowed roots and "
                "blocked sub-paths."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_filesystem_mcp_allowed_roots",
            "description": (
                "Restrict the Filesystem MCP server to only these absolute root folder(s). "
                "Pass an empty list to remove the extra restriction and fall back to whatever "
                "roots the server itself was launched with."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "roots": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Absolute folder paths the Filesystem MCP is allowed to touch."
                    }
                },
                "required": ["roots"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "block_filesystem_mcp_subpath",
            "description": (
                "Block one specific absolute sub-path on the Filesystem MCP, even if it sits "
                "inside an otherwise-allowed root (e.g. a .git folder, a secrets/ directory)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute path to block."}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "unblock_filesystem_mcp_subpath",
            "description": "Remove a previously blocked sub-path on the Filesystem MCP.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute path to unblock."}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_steps",
            "description": (
                "Write your own ordered checklist for a multi-stage task (3+ distinct stages) so progress is tracked and shown to the user. "
                "Refused with [BLOCKED] if the user already defined steps for this chat. Do NOT use for simple one-shot requests or plain Q&A."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "steps": {"type": "array", "items": {"type": "string"}, "description": "2-60 short, concrete steps in execution order."}
                },
                "required": ["steps"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "complete_step",
            "description": (
                "Check off the NEXT unchecked step of the active STEP CHECKLIST right after you finished it. Steps must be completed in order. "
                "When verification is on, you must first actually verify the result and pass a concrete 1-2 sentence proof. "
                "Do not call for a step that failed or is blocked."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "step": {"type": "integer", "description": "1-based step number."},
                    "proof": {"type": "string", "description": "Concrete evidence the step is done (required when verification is on)."}
                },
                "required": ["step"],
            },
        },
    },
]

# =============================================================================

