"""Text vs. vision, same goals, same browser:  python -m webagent.compare
Offline it runs the heuristic baseline; with ANTHROPIC_API_KEY it also runs Claude in text, vision and vision+text modes."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from .agent import run_agent
from .browser import Browser, serve_site
from .goals import GOALS
from .policies import ClaudePolicy, ClaudeVisionPolicy, HeuristicPolicy


def main() -> None:
    live = bool(os.environ.get("ANTHROPIC_API_KEY"))
    makers = {"heuristic (text)": HeuristicPolicy}
    if live:
        makers.update({"claude text": ClaudePolicy, "claude vision": ClaudeVisionPolicy,
                       "claude vision+text": lambda: ClaudeVisionPolicy(use_text=True)})
    else:
        print("ANTHROPIC_API_KEY not set: running the offline baseline only (no VLM column).\n")
    base, stop = serve_site()
    br = Browser()
    rows = {g: {} for g in GOALS}
    try:
        for pname, mk in makers.items():
            for g in GOALS:
                r = run_agent(GOALS[g], mk(), br, base, Path(tempfile.mkdtemp(prefix="cmp_")), max_steps=8)
                rows[g][pname] = f"{r.outcome} ({len(r.steps)} steps)"
    finally:
        br.close(); stop()
    cols = list(makers)
    print("| goal | " + " | ".join(cols) + " |\n|---|" + "---|" * len(cols))
    for g, v in rows.items():
        print(f"| {GOALS[g].text} | " + " | ".join(v[c] for c in cols) + " |")


if __name__ == "__main__":
    main()
