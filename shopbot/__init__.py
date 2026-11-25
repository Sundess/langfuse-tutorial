"""ShopBot: the app you build up across the course.

Files you edit (TODOs tagged with their lesson, e.g. TODO[L03.2]):
    config.py  llm.py  tools.py  agent.py  judge.py
Given files (no TODOs): content/

Swapping in the solutions
-------------------------
Stuck on one file but want to keep going? Set SHOPBOT_IMPL and `import shopbot.X`
loads solutions/shopbot/X.py instead of your file. Your files are never touched.

    SHOPBOT_IMPL=solutions              uv run ...   # every module from solutions/
    SHOPBOT_IMPL=solutions:tools,agent  uv run ...   # only these modules
    (unset)                             uv run ...   # all your own code
"""

import importlib.abc
import importlib.util
import os
import sys
from pathlib import Path

_SOLUTIONS_DIR = Path(__file__).resolve().parent.parent / "solutions" / "shopbot"
_SWAPPABLE = {"config", "llm", "tools", "agent", "judge"}


def _modules_to_swap() -> set[str]:
    value = os.getenv("SHOPBOT_IMPL", "").strip()
    if not value:
        return set()
    if value == "solutions":
        return set(_SWAPPABLE)
    if value.startswith("solutions:"):
        return {m.strip() for m in value.split(":", 1)[1].split(",") if m.strip()} & _SWAPPABLE
    raise ValueError(f"SHOPBOT_IMPL={value!r}: use 'solutions' or 'solutions:mod1,mod2'")


class _SolutionFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        parts = fullname.split(".")
        if len(parts) == 2 and parts[0] == "shopbot" and parts[1] in _modules_to_swap():
            return importlib.util.spec_from_file_location(fullname, _SOLUTIONS_DIR / f"{parts[1]}.py")
        return None


if not any(isinstance(f, _SolutionFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _SolutionFinder())
