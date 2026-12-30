"""An isolated HOME must never inherit the real configuration of an AI app."""
import os


def isolated_env():
    overrides = {"XDG_STATE_HOME", "CODEX_HOME", "HERMES_HOME", "CLAUDE_CONFIG_DIR", "GEMINI_CLI_HOME", "T3CODE_HOME", "DSH_HOME"}
    return {k: v for k, v in os.environ.items() if k not in overrides}
