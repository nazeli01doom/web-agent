# web-agent: give it a goal, it browses until the goal is met

> A browser agent in ~300 lines. You give it a goal in plain words; it looks at the page, picks an action, acts, and repeats
> in a real Chrome until the goal is reached, proven impossible, or it runs out of steps.

**[See the runs with step-by-step screenshots](https://nazeli01doom.github.io/web-agent/)**

```mermaid
flowchart LR
  G([goal]) --> O[Observe<br/>URL, text, numbered clickable elements]
  O --> D{Policy decides}
  D -->|click / type / goto| A[Act in Chrome via Playwright]
  A --> O
  D -->|done| V[Verifier checks the FINAL page]
  V --> R([success / honest failure / wrong claim])
  O -.->|same page 3x| L([stuck: stop])
```

## Try it

```bash
pip install -r requirements.txt
python -m webagent.cli --all --report docs/index.html   # runs 3 goals on a local demo shop
python -m webagent.cli cart --headed                    # watch the browser move
python -m webagent.cli price --claude                   # let Claude be the policy (needs ANTHROPIC_API_KEY)
pytest
```

Uses the Chrome already installed on your machine (falls back to Playwright's Chromium).

## What a run looks like

```
GOAL: Add the Desk lamp to the cart
  1. click 'Catalog'     index.html          no link matches the goal yet; exploring 'Catalog'
  2. click 'Desk lamp'   catalog.html        link 'Desk lamp' overlaps the goal (score 2.5)
  3. click 'Add to cart' product-lamp.html   item page matches goal and is in stock
  4. done                cart.html?item=lamp cart confirms the item was added
  -> SUCCESS

GOAL: Add the Ceramic mug to the cart
  3. done  product-mug.html   availability says Out of stock; refusing to fake success
  -> HONEST_FAILURE
```

## Vision mode (text vs. pixels)

`ClaudeVisionPolicy` gives the model a **screenshot** instead of page text. Clickable elements are boxed and numbered
on the image (Set-of-Marks prompting), so the model can still answer "click 7". `use_text=True` adds the element list
(vision+text); the default is pure vision.

The goal `gift` ("Find the price of the Gift card") is built to need it: the price is drawn into a `<canvas>`, so it is
not in the page text at all. The text-only heuristic policy gets there and honestly fails.

```bash
python -m webagent.compare     # same goals, text vs vision; adds Claude columns when ANTHROPIC_API_KEY is set
```

**Status, stated plainly:** the vision pipeline (marked screenshots, image request format, parsing, the canvas goal) is
implemented and unit-tested, and the text baseline fails the canvas goal as designed. **I have not yet run it against a
live vision model**, so there are no vision accuracy numbers here. Run `compare` with a key to produce them.

## Design decisions (what makes it more than a demo)

- **Observation is an interface, not a screenshot.** Every visible link/button/input gets a numeric id; the policy
  answers "click 7", which is cheap, deterministic and debuggable.
- **The policy is swappable.** `HeuristicPolicy` (offline, scores links by overlap with the goal) and `ClaudePolicy`
  (asks a model for a JSON action) share one `decide()` interface. Everything else, the loop, the verifier, the report,
  is identical.
- **Success is verified, not claimed.** The harness checks the final page against the goal. A test uses a policy that
  lies ("done!") and the run is scored `wrong_claim`.
- **Impossible goals end honestly.** "Add the mug to the cart" when the mug is out of stock ends as a correct refusal,
  not a fake success.
- **Safety rails:** step limit, loop detection (same page 3 times), per-action error capture. Page text is treated as
  untrusted data in the Claude prompt (prompt-injection awareness), though I have not red-teamed it.
- **Every step is recorded** with a screenshot, so a failed run can be diagnosed by looking at it.

**Honest limits:** the demo site is a small local shop I wrote, so the heuristic policy is tuned to its shape; it is
a harness for studying agent behaviour, not a general-purpose web agent. The Claude policy is tested with a stubbed
client only. No login flows, popups, iframes or CAPTCHAs; it will not try to bypass any.

## Layout

| File | Role |
|---|---|
| `webagent/browser.py` | Playwright wrapper, element tagging, local site server |
| `webagent/policies.py` | heuristic and Claude policies |
| `webagent/agent.py` | the loop, verification, loop/step-limit guards |
| `webagent/report.py` | HTML report with screenshots |
| `site/` | the demo shop |
| `webagent/compare.py` | text vs vision comparison table |
| `tests/` | 12 tests incl. real-browser end-to-end |

Built with Claude Code as a pair programmer; design decisions and evaluation approach are mine.
