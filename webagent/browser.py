from __future__ import annotations

import http.server
import socketserver
import threading
from functools import partial
from pathlib import Path

from .types import Element, Observation

SITE = Path(__file__).resolve().parent.parent / "site"

_TAG_JS = """
() => {
  const out = []; let id = 0;
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
                     return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  document.querySelectorAll('a[href], button, input:not([type=hidden]), textarea, select').forEach(e => {
    if (!vis(e)) return;
    e.setAttribute('data-wa-id', String(id));
    const tag = e.tagName.toLowerCase();
    const kind = tag === 'a' ? 'link' : (tag === 'button' || e.type === 'submit') ? 'button' : 'input';
    const text = (e.innerText || e.value || e.placeholder || e.getAttribute('aria-label') || e.name || '').trim().slice(0, 80);
    out.push({id: id, kind: kind, text: text, href: e.getAttribute('href') || ''});
    id++;
  });
  return out;
}
"""


_MARK_JS = """
() => {
  document.querySelectorAll('[data-wa-id]').forEach(e => {
    const r = e.getBoundingClientRect();
    const b = document.createElement('div'); b.className = '__wa_mark';
    b.style.cssText = `position:fixed;left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px;` +
      'border:2px solid #e11d48;box-sizing:border-box;z-index:2147483647;pointer-events:none';
    const t = document.createElement('span'); t.textContent = e.getAttribute('data-wa-id');
    t.style.cssText = 'position:absolute;left:-2px;top:-18px;background:#e11d48;color:#fff;font:bold 12px monospace;padding:0 4px;border-radius:3px';
    b.appendChild(t); document.body.appendChild(b);
  });
}
"""
_UNMARK_JS = "() => document.querySelectorAll('.__wa_mark').forEach(e => e.remove())"


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):  # keep the console clean
        pass


def serve_site(directory: Path = SITE):
    """Serve the demo site on a free local port. Returns (base_url, shutdown)."""
    handler = partial(_Quiet, directory=str(directory))
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}", srv.shutdown


class Browser:
    """Thin Playwright wrapper using the Chrome already installed on the machine."""

    def __init__(self, headless: bool = True):
        from playwright.sync_api import sync_playwright

        self._pw = sync_playwright().start()
        try:
            self._b = self._pw.chromium.launch(channel="chrome", headless=headless)
        except Exception:
            self._b = self._pw.chromium.launch(headless=headless)  # falls back to Playwright's own Chromium
        self.page = self._b.new_page(viewport={"width": 960, "height": 640})

    def goto(self, url: str) -> None:
        self.page.goto(url, wait_until="load", timeout=15000)

    def observe(self) -> Observation:
        els = self.page.evaluate(_TAG_JS)
        text = self.page.evaluate("() => document.body.innerText")
        return Observation(self.page.url, self.page.title(), " ".join(text.split()),
                           [Element(**e) for e in els])

    def click(self, i: int) -> None:
        self.page.click(f'[data-wa-id="{i}"]', timeout=5000)
        self.page.wait_for_load_state("load")

    def type(self, i: int, value: str) -> None:
        self.page.fill(f'[data-wa-id="{i}"]', value, timeout=5000)

    def screenshot(self, path: str) -> None:
        self.page.screenshot(path=path)

    def screenshot_marked(self, path: str) -> None:
        """Screenshot with each clickable element boxed and numbered, so a vision model can say 'click 7'."""
        self.page.evaluate(_MARK_JS)
        try:
            self.page.screenshot(path=path)
        finally:
            self.page.evaluate(_UNMARK_JS)

    def close(self) -> None:
        self._b.close()
        self._pw.stop()
