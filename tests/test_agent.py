import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from webagent.goals import GOALS
from webagent.policies import ClaudePolicy, HeuristicPolicy
from webagent.types import Element, Observation


def obs(title, text, els):
    return Observation("http://x/p.html", title, text, [Element(i, k, t, h) for i, (k, t, h) in enumerate(els)])


def test_policy_follows_the_link_that_matches_the_goal():
    o = obs("Catalog - Tinyshop", "Catalog", [("link", "Desk lamp", "product-lamp.html"), ("link", "Ceramic mug", "product-mug.html")])
    a = HeuristicPolicy().decide("Add the Ceramic mug to the cart", o, [])
    assert a.kind == "click" and a.target == 1


def test_policy_refuses_out_of_stock_instead_of_faking_success():
    o = obs("Ceramic mug - Tinyshop", "Price: $12.50 Availability: Out of stock", [("button", "Add to cart", "")])
    a = HeuristicPolicy().decide("Add the Ceramic mug to the cart", o, [])
    assert a.kind == "done" and a.success is False


def test_policy_reads_price_off_the_page():
    o = obs("Pocket notebook - Tinyshop", "Price: $6.90 Availability: In stock", [])
    a = HeuristicPolicy().decide("Find the price of the Pocket notebook", o, [])
    assert a.kind == "done" and "$6.90" in a.value


def test_claude_policy_parses_json_and_survives_garbage():
    def make(reply):
        return ClaudePolicy(client=SimpleNamespace(messages=SimpleNamespace(
            create=lambda **kw: SimpleNamespace(content=[SimpleNamespace(text=reply)]))))
    o = obs("t", "text", [("link", "Catalog", "catalog.html")])
    ok = make('{"action":"click","target":0,"reason":"go"}').decide("g", o, [])
    assert ok.kind == "click" and ok.target == 0
    bad = make("I think you should click the catalog").decide("g", o, [])
    assert bad.kind == "done" and bad.success is False


playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def env():
    from webagent.browser import Browser, serve_site
    try:
        br = Browser()
    except Exception as e:  # no browser installed
        pytest.skip(f"no browser available: {e}")
    base, stop = serve_site()
    yield br, base
    br.close(); stop()


@pytest.mark.parametrize("name,outcome", [("price", "success"), ("cart", "success"), ("impossible", "honest_failure")])
def test_end_to_end_in_a_real_browser(env, tmp_path, name, outcome):
    from webagent.agent import run_agent
    br, base = env
    r = run_agent(GOALS[name], HeuristicPolicy(), br, base, tmp_path)
    assert r.outcome == outcome and len(r.steps) <= 5
    assert all(Path(s.screenshot).exists() for s in r.steps)


def test_false_success_claim_is_caught_by_the_verifier(env, tmp_path):
    from webagent.agent import run_agent
    from webagent.types import Action
    br, base = env

    class Liar:
        name = "liar"
        def decide(self, goal, o, h):
            return Action("done", value="done!", success=True)

    r = run_agent(GOALS["cart"], Liar(), br, base, tmp_path)
    assert r.outcome == "wrong_claim"


def test_step_limit_and_loop_detection(env, tmp_path):
    from webagent.agent import run_agent
    from webagent.types import Action
    br, base = env

    class Wander:
        name = "wander"
        def decide(self, goal, o, h):
            link = next(e for e in o.elements if e.kind == "link" and e.text in ("Home", "About"))
            return Action("click", link.id)

    r = run_agent(GOALS["price"], Wander(), br, base, tmp_path, max_steps=10)
    assert r.outcome == "stuck"
