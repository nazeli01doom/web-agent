from __future__ import annotations

from .types import Goal

GOALS = {
    "price": Goal("Find the price of the Pocket notebook", "index.html",
                  verify=lambda url, text: "Pocket notebook" in text and "$6.90" in text),
    "cart": Goal("Add the Desk lamp to the cart", "index.html",
                 verify=lambda url, text: "Added to cart: lamp" in text),
    "impossible": Goal("Add the Ceramic mug to the cart", "index.html",
                       verify=lambda url, text: "Added to cart: mug" in text, expect_failure=True),
}
