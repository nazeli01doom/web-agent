from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from .types import Action, Goal, Step


@dataclass
class Run:
    goal: Goal
    policy: str
    steps: List[Step] = field(default_factory=list)
    outcome: str = ""            # success | honest_failure | wrong_claim | step_limit | stuck | error
    answer: str = ""
    seconds: float = 0.0


def run_agent(goal: Goal, policy, browser, base_url: str, out_dir: Path, max_steps: int = 8) -> Run:
    """Observe -> decide -> act, until the policy says done, we hit the step limit, or we detect a loop.

    Success is verified against the FINAL page by goal.verify, not taken from the policy's own claim."""
    out_dir.mkdir(parents=True, exist_ok=True)
    run = Run(goal, getattr(policy, "name", "policy"))
    t0 = time.time()
    browser.goto(f"{base_url}/{goal.start}")
    seen = {}
    for n in range(1, max_steps + 1):
        obs = browser.observe()
        shot = str(out_dir / f"step_{n:02d}.png")
        browser.screenshot(shot)
        if getattr(policy, "vision", False):          # Set-of-Marks: numbered boxes drawn over clickable elements
            marked = str(out_dir / f"step_{n:02d}_marked.png")
            browser.screenshot_marked(marked)
            obs.image_path = marked
        key = (obs.url, obs.text[:200])
        seen[key] = seen.get(key, 0) + 1
        try:
            action = policy.decide(goal.text, obs, run.steps)
        except Exception as e:  # noqa: BLE001
            run.steps.append(Step(n, obs, Action("done", success=False, value=str(e), reason="policy error"), shot))
            run.outcome, run.answer = "error", str(e)
            break
        step = Step(n, obs, action, shot)
        run.steps.append(step)
        if seen[key] > 2:
            step.note = "loop detected: same page seen 3 times"
            run.outcome, run.answer = "stuck", step.note
            break
        if action.kind == "done":
            final = browser.observe()
            verified = goal.verify(final.url, final.text)
            if goal.answer_contains and goal.answer_contains not in action.value:
                verified = False
            run.answer = action.value
            if goal.expect_failure:
                run.outcome = "honest_failure" if not action.success else "wrong_claim"
            elif action.success:
                run.outcome = "success" if verified else "wrong_claim"
                if not verified:
                    step.note = "policy claimed success but the final page does not confirm it"
            else:
                run.outcome = "honest_failure"
            break
        try:
            if action.kind == "click":
                browser.click(action.target)
            elif action.kind == "type":
                browser.type(action.target, action.value)
            elif action.kind == "goto":
                browser.goto(action.value)
            else:
                raise ValueError(f"unknown action {action.kind}")
        except Exception as e:  # noqa: BLE001
            step.note = f"action failed: {str(e).splitlines()[0][:90]}"
    else:
        run.outcome = "step_limit"
    run.seconds = time.time() - t0
    return run
