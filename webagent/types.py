from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Element:
    id: int
    kind: str      # link | button | input
    text: str
    href: str = ""


@dataclass
class Observation:
    url: str
    title: str
    text: str
    elements: List[Element]
    image_path: str = ""      # marked screenshot, set only for vision policies


@dataclass
class Action:
    kind: str                  # click | type | goto | done
    target: Optional[int] = None
    value: str = ""            # text to type, url, or the final answer
    success: bool = True       # for done
    reason: str = ""


@dataclass
class Step:
    n: int
    obs: Observation
    action: Action
    screenshot: str = ""       # path
    note: str = ""


@dataclass
class Goal:
    text: str
    start: str                                          # relative page, e.g. "index.html"
    verify: Callable[[str, str], bool] = lambda url, text: False   # judge success from the FINAL page, not from the policy's claim
    answer_contains: str = ""                         # if set, a success claim must include this text in its answer
    expect_failure: bool = False                        # goal is impossible by design (agent must say so)
