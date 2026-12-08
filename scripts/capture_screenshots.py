#!/usr/bin/env python3
"""Capture real PromptBuilder UI screenshots for README (vendor tree + plugin marketplace).

Starts a tiny HTTP static server + JSON-RPC bridge over the real Python Api
(so the web UI boots without pywebview), then uses Playwright/Chromium.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import traceback
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.chdir(ROOT)

DATA = Path(os.environ.get("PROMPTBUILDER_SHOT_DATA") or (tempfile.gettempdir() + "/pb-shot-data-v214"))
DATA.mkdir(parents=True, exist_ok=True)
os.environ["PROMPTBUILDER_DATA_DIR"] = str(DATA)

OUT = Path(os.environ.get("PROMPTBUILDER_SHOT_OUT") or (ROOT / "docs" / "screenshots"))
OUT.mkdir(parents=True, exist_ok=True)

# skip first-run onboarding
from settings_store import ONBOARDING_VERSION, load_settings, save_settings  # noqa: E402

s = load_settings()
s["onboarding"] = ONBOARDING_VERSION
s["theme"] = "dark"
save_settings(s)

from api import Api  # noqa: E402
from history_store import HistoryStore  # noqa: E402
from plugin_store import ensure_seed_installed  # noqa: E402
from prompts_store import PromptStore  # noqa: E402
from revisions_store import RevisionsStore  # noqa: E402

print("loading PromptStore…", flush=True)
store = PromptStore()
ensure_seed_installed()
api = Api(store, revisions=RevisionsStore(), history=HistoryStore())
print("Api ready", flush=True)

WEB = ROOT / "web"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(WEB), **kw)

    def log_message(self, fmt, *args):
        return

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_POST(self):
        if self.path.split("?")[0] != "/rpc":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
            method = payload.get("method")
            args = payload.get("args") or []
            fn = getattr(api, method, None)
            if not callable(fn):
                raise AttributeError(f"unknown method {method}")
            result = fn(*args)
            body = json.dumps({"ok": True, "result": result}, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._cors()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            traceback.print_exc()
            body = json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._cors()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def start_server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


BRIDGE_JS = r"""
(() => {
  const rpc = async (method, args) => {
    const res = await fetch('/rpc', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ method, args: args || [] }),
    });
    const data = await res.json();
    if (!data.ok) throw new Error(data.error || 'rpc failed');
    return data.result;
  };
  const api = new Proxy({}, {
    get(_t, prop) {
      if (prop === 'then') return undefined;
      return (...args) => rpc(String(prop), args);
    }
  });
  window.pywebview = { api };
  window.dispatchEvent(new Event('pywebviewready'));
})();
"""


async def capture(base: str):
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=os.environ.get("CHROME_PATH", "/usr/bin/google-chrome"),
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--window-size=1440,900"],
        )
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.add_init_script(BRIDGE_JS)
        await page.goto(base + "/", wait_until="networkidle", timeout=120000)
        # wait for tree / version
        await page.wait_for_selector("#list .tree-role, #list .tree-row", timeout=120000)
        await page.wait_for_timeout(800)

        # dismiss leftover overlays if any
        for sel in ["#onboardingOverlay .btn", '[data-close="onboarding"]', "#onboardingSkip"]:
            try:
                el = page.locator(sel).first
                if await el.count() and await el.is_visible():
                    await el.click()
                    await page.wait_for_timeout(300)
            except Exception:
                pass

        # Expand gstack (manageable size) + one category; also expand Matt Pocock briefly for multi-vendor look
        for role_id in ["vendor-gstack", "vendor-mattpocock-skills", "vendor-bmad-method"]:
            row = page.locator(f'[data-toggle-role="{role_id}"]')
            if await row.count():
                # only click if not open
                role = page.locator(f'.tree-role[data-role-id="{role_id}"]')
                cls = await role.get_attribute("class") or ""
                if "open" not in cls:
                    await row.click()
                    await page.wait_for_timeout(400)

        # Expand first category under gstack
        cat = page.locator('.tree-role[data-role-id="vendor-gstack"] [data-toggle-cat]').first
        if await cat.count():
            await cat.click()
            await page.wait_for_timeout(500)

        # Click first prompt under gstack
        prompt = page.locator('.tree-role[data-role-id="vendor-gstack"] .item.tree-leaf').first
        if await prompt.count():
            await prompt.click()
            await page.wait_for_timeout(800)

        # Ensure title bar / version visible if present
        ver = await page.locator("#aboutVer, .titlebar, #appTitle, header").first.text_content() if await page.locator("header, .titlebar").count() else ""
        print("header snippet:", (ver or "")[:120], flush=True)

        shot1 = OUT / "01-main.png"
        await page.screenshot(path=str(shot1), full_page=False)
        print("wrote", shot1, flush=True)

        # Plugin marketplace — ensure modal uses overlay semantics then open
        await page.evaluate("""() => {
          const m = document.querySelector('#pluginsModal');
          if (m && !m.classList.contains('overlay')) m.classList.add('overlay');
        }""")
        await page.locator("#pluginsBtn").click()
        await page.wait_for_function("""() => {
          const m = document.querySelector('#pluginsModal');
          return m && !m.classList.contains('hidden') && m.querySelectorAll('.plugin-card').length >= 3;
        }""", timeout=60000)
        await page.wait_for_timeout(500)
        box = await page.locator("#pluginsModal .modal").bounding_box()
        print("plugins modal box", box, flush=True)
        assert box and box["width"] > 200 and box["height"] > 200, "marketplace modal not visible"
        await page.locator("#pluginsModal .modal-body").evaluate("el => { el.scrollTop = 0; }")
        shot2 = OUT / "02-plugins.png"
        await page.screenshot(path=str(shot2), full_page=False)
        print("wrote", shot2, flush=True)

        # Close marketplace, open settings → about
        close = page.locator('#pluginsModal [data-close="pluginsModal"]').first
        if await close.count():
            await close.click()
            await page.wait_for_timeout(300)

        await page.locator("#settingsBtn").click()
        await page.wait_for_selector("#settingsOverlay:not(.hidden), #settingsModal:not(.hidden), .modal-back:not(.hidden) [data-pane]", timeout=30000)
        about_tab = page.locator('button[data-sec="about"]')
        if await about_tab.count():
            await about_tab.click()
            await page.wait_for_timeout(400)
        shot3 = OUT / "03-settings.png"
        await page.screenshot(path=str(shot3), full_page=False)
        print("wrote", shot3, flush=True)

        await browser.close()


def main():
    httpd, port = start_server()
    base = f"http://127.0.0.1:{port}"
    print("serving", base, flush=True)
    import asyncio
    asyncio.run(capture(base))
    httpd.shutdown()


if __name__ == "__main__":
    main()
