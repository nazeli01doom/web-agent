from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import List

from .agent import Run

BADGE = {"success": ("#34d399", "✓ goal reached"), "honest_failure": ("#fbbf24", "✓ correctly refused: goal impossible"),
         "wrong_claim": ("#f87171", "✗ claimed success falsely"), "step_limit": ("#f87171", "✗ step limit"),
         "stuck": ("#f87171", "✗ stuck in a loop"), "error": ("#f87171", "✗ error")}


def _img(path: str) -> str:
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def render(runs: List[Run]) -> str:
    cards = []
    for r in runs:
        color, label = BADGE.get(r.outcome, ("#a8a29e", r.outcome))
        steps = []
        for s in r.steps:
            a = s.action
            tgt = next((e.text for e in s.obs.elements if e.id == a.target), "") if a.target is not None else ""
            act = f"{a.kind.upper()} “{html.escape(tgt)}”" if tgt else a.kind.upper()
            steps.append(f'<div class="step"><img src="{_img(s.screenshot)}"><div><b>Step {s.n}</b> <code>{html.escape(s.obs.url.split("/",3)[-1])}</code>'
                         f'<p class="act">{act}</p><p class="why">{html.escape(a.reason)}</p>'
                         + (f'<p class="warn">{html.escape(s.note)}</p>' if s.note else "")
                         + (f'<p class="ans">Answer: {html.escape(a.value)}</p>' if a.kind == "done" else "") + "</div></div>")
        cards.append(f'<section><h2>Goal: “{html.escape(r.goal.text)}”</h2>'
                     f'<p><span class="b" style="background:{color}">{label}</span> {len(r.steps)} steps · {r.seconds:.1f}s · policy: {r.policy}</p>'
                     f'{"".join(steps)}</section>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>web-agent: runs</title><style>
body{{font:16px/1.55 system-ui;background:#0c0a09;color:#fafaf9;max-width:960px;margin:0 auto;padding:32px 20px}}
a{{color:#a5b4fc}}section{{margin:40px 0}}.b{{color:#052e16;padding:2px 10px;border-radius:99px;font-weight:700;font-size:14px}}
.step{{display:grid;grid-template-columns:340px 1fr;gap:16px;margin:14px 0;background:#1c1917;border-radius:12px;padding:12px}}
.step img{{width:100%;border-radius:8px;border:1px solid #292524}}code{{color:#a8a29e}}.act{{font-weight:700;margin:6px 0 2px}}
.why{{color:#d6d3d1;margin:0}}.warn{{color:#fca5a5}}.ans{{color:#86efac;font-weight:700}}@media(max-width:700px){{.step{{grid-template-columns:1fr}}}}</style>
<h1>web-agent: give it a goal, watch it browse</h1>
<p>Each card is a real run in headless Chrome against a local demo shop. The agent sees page text and a list of clickable
elements, picks an action, and repeats. Success is verified on the final page, not taken on the agent's word.</p>
{''.join(cards)}
<p><a href="https://github.com/nazeli01doom/web-agent">Source on GitHub</a></p></html>"""
