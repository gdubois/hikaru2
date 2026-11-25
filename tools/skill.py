"""Where the translate-retro-game skill lives. Repo scripts do `from skill import SKILL`; `python tools/skill.py` prints it.

Copied into a game repo's tools/ at setup. Env TRANSLATE_SKILL overrides the default (a non-plugin install).
Gate tool: repo-shaped (this repo's vendored skill folder), stays by design.
"""
import os, sys

# This repo vendors the skill at .agents/skills/; env override wins, plugin path is the fallback.
_repo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     ".agents", "skills", "translate-retro-game")
_default = _repo if os.path.isfile(os.path.join(_repo, "SKILL.md")) else os.path.expanduser(
    "~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game")
SKILL = os.environ.get("TRANSLATE_SKILL") or _default
if not os.path.isfile(os.path.join(SKILL, "SKILL.md")):
    sys.exit(f"translate-retro-game skill not found at {SKILL}: install the plugin, or set TRANSLATE_SKILL to its folder")
SCRIPTS = os.path.join(SKILL, "scripts")

if __name__ == "__main__":
    print(SKILL.replace("\\", "/"))
