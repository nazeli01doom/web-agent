"""python -m webagent.cli price          # run a built-in goal
   python -m webagent.cli --all --report docs/index.html
   python -m webagent.cli price --claude  # use Claude as the policy"""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from .agent import run_agent
from .browser import Browser, serve_site
from .goals import GOALS
from .policies import ClaudePolicy, HeuristicPolicy
from .report import render


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("goal", nargs="?", choices=sorted(GOALS))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--claude", action="store_true", help="use Claude as policy (needs ANTHROPIC_API_KEY)")
    ap.add_argument("--report", help="write an HTML report with step screenshots")
    ap.add_argument("--headed", action="store_true", help="show the browser window")
    a = ap.parse_args()
    names = sorted(GOALS) if a.all else [a.goal or "price"]
    base, stop = serve_site()
    br = Browser(headless=not a.headed)
    runs = []
    try:
        for name in names:
            work = Path(tempfile.mkdtemp(prefix=f"webagent_{name}_"))
            policy = ClaudePolicy() if a.claude else HeuristicPolicy()
            r = run_agent(GOALS[name], policy, br, base, work)
            runs.append(r)
            print(f"\nGOAL: {r.goal.text}")
            for s in r.steps:
                act = s.action
                tgt = next((e.text for e in s.obs.elements if e.id == act.target), "") if act.target is not None else ""
                print(f"  {s.n}. {act.kind:<5} {tgt!r:<20} {s.obs.url.split('/',3)[-1]:<22} {act.reason}")
            print(f"  -> {r.outcome.upper()}: {r.answer}  ({len(r.steps)} steps, {r.seconds:.1f}s)")
    finally:
        br.close()
        stop()
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(render(runs), encoding="utf-8")
        print("\nreport:", a.report)


if __name__ == "__main__":
    main()
