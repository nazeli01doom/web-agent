from __future__ import annotations

from .types import Goal

GOALS = {
    "price": Goal("Find the price of the Pocket notebook", "index.html",
                  verify=lambda url, text: "Pocket notebook" in text and "$6.90" in text),
    "cart": Goal("Add the Desk lamp to the cart", "index.html",
                 verify=lambda url, text: "Added to cart: lamp" in text),
    "impossible": Goal("Add the Ceramic mug to the cart", "index.html",
                       verify=lambda url, text: "Added to cart: mug" in text, expect_failure=True),
    # The price exists only as pixels in a <canvas>: page text cannot contain it. Needs a vision model.
    "gift": Goal("Find the price of the Gift card", "index.html",
                 verify=lambda url, text: "product-giftcard" in url, answer_contains="25"),
}
