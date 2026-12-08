"""Signed-in page sessions of a local Home Assistant copy, in headless Chromium,
over the DevTools protocol (technique T6).

This is a library, not a CLI: the walk scripts import it. The copy's address
comes from HL_BASE (default http://localhost:8123 — the address of a copy, never
the house); the test user's credentials come from HL_USER and HL_PASS. The
session token is written into the page's own storage the way the page keeps it,
and removed when the session closes; the browser profile is deleted too.

Guards: sign-in is refused for any non-loopback address. Nothing here ever
targets the Home Assistant of a house.
"""
import asyncio
import base64
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

import aiohttp

BASE = os.environ.get("HL_BASE", "http://localhost:8123")
PORT = 9333
PROFILE = os.environ.get("HA_PROFILE_DIR", "/tmp/ha-ui-session-profile")

CLIENT_ID = "https://example.com"

DEEP = """
  function deepAll(predicate, root = document, found = []) {
    for (const element of root.querySelectorAll("*")) {
      if (predicate(element)) found.push(element);
      if (element.shadowRoot) deepAll(predicate, element.shadowRoot, found);
    }
    return found;
  }
  function deep(predicate, root = document) { return deepAll(predicate, root)[0] || null; }
"""


def local_base(base=BASE):
    """Refuse to sign in anywhere but a loopback copy."""
    host = urllib.parse.urlparse(base).hostname or ""
    if host not in ("localhost", "127.0.0.1", "::1"):
        raise SystemExit(
            f"refusing to sign in at {base!r}: this library drives a local test copy only "
            "(rules 3 and 4 of the skill: the house is read-only, other copies are not ours)"
        )
    return base


def rest(path, data, base=BASE, form=False):
    body = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    request = urllib.request.Request(
        base + path, data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded" if form else "application/json"},
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode())


def credentials():
    user, password = os.environ.get("HL_USER"), os.environ.get("HL_PASS")
    if not user or not password:
        raise SystemExit("set HL_USER and HL_PASS (the test copy's user); the password is never an argument")
    return user, password


def sign_in(base=BASE):
    """The way the page signs in: a login flow, then the token exchange."""
    base = local_base(base)
    user, password = credentials()
    flow = rest("/auth/login_flow", {"client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID + "/cb"}, base=base)
    step = rest("/auth/login_flow/" + flow["flow_id"], {"client_id": CLIENT_ID, "username": user, "password": password}, base=base)
    return rest("/auth/token", {"grant_type": "authorization_code", "client_id": CLIENT_ID, "code": step["result"]}, base=base, form=True)


def chrome_binary():
    """HA_CHROME wins; otherwise a chromium on PATH; never a machine path."""
    found = os.environ.get("HA_CHROME") or shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
    if not found:
        raise SystemExit("no Chromium found: set HA_CHROME to the browser binary")
    return found


class Browser:
    def __init__(self, ws):
        self.ws, self.number, self.session, self.console = ws, 0, None, []

    async def send(self, method, params=None):
        self.number += 1
        identifier = self.number
        await self.ws.send_json({"id": identifier, "method": method, "params": params or {}, **({"sessionId": self.session} if self.session else {})})
        while True:
            message = await self.ws.receive()
            if message.type != aiohttp.WSMsgType.TEXT:
                raise RuntimeError("the debugging socket closed")
            data = json.loads(message.data)
            if data.get("id") == identifier:
                if "error" in data:
                    raise RuntimeError(f"{method}: {data['error']}")
                return data.get("result", {})
            if data.get("method") in ("Runtime.exceptionThrown", "Log.entryAdded"):
                self.console.append(data["params"])

    async def javascript(self, expression, wait=0.5):
        result = await self.send("Runtime.evaluate", {"expression": expression, "awaitPromise": True, "returnByValue": True})
        if "exceptionDetails" in result:
            details = result["exceptionDetails"]
            raise RuntimeError("the page raised: " + str(details.get("exception", {}).get("description") or details)[:600])
        await asyncio.sleep(wait)
        return result.get("result", {}).get("value")

    async def picture(self, folder, name):
        result = await self.send("Page.captureScreenshot", {"format": "png"})
        with open(os.path.join(folder, name), "wb") as handle:
            handle.write(base64.b64decode(result["data"]))
        return name

    def problems(self):
        """The errors and warnings the page itself logged, as short lines."""
        lines = []
        for entry in self.console:
            if "exceptionDetails" in entry:
                details = entry["exceptionDetails"]
                lines.append("exception: " + str(details.get("exception", {}).get("description") or details.get("text"))[:300])
            else:
                item = entry.get("entry", {})
                if item.get("level") in ("error", "warning"):
                    lines.append(f"{item.get('level')} [{item.get('source')}]: " + str(item.get("text"))[:300])
        return lines


class Session:
    """A signed-in page of the local copy, open for as long as the `with` lasts.

    `--fresh-copy` flows use their own HL_BASE and user; the address given at
    import time is the default for every walk that imports this module.
    """

    def __init__(self, base=BASE):
        self.base = local_base(base)

    async def __aenter__(self):
        tokens = sign_in(self.base)
        shutil.rmtree(PROFILE, ignore_errors=True)  # a browser profile is deleted after use (rule 6)
        self.chrome = subprocess.Popen(
            [chrome_binary(), "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={PROFILE}",
             "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--window-size=1320,1100", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        address = None
        for _ in range(60):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=2) as response:
                    address = json.loads(response.read().decode())["webSocketDebuggerUrl"]
                break
            except (urllib.error.URLError, KeyError):
                await asyncio.sleep(0.5)
        if address is None:
            self.chrome.kill()
            raise RuntimeError("the debugging port of the browser never opened")
        self.session_http = aiohttp.ClientSession()
        self.browser = Browser(await self.session_http.ws_connect(address, max_msg_size=0))
        target = (await self.browser.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
        self.browser.session = (await self.browser.send("Target.attachToTarget", {"targetId": target, "flatten": True}))["sessionId"]
        await self.browser.send("Page.enable")
        await self.browser.send("Runtime.enable")
        await self.browser.send("Log.enable")
        await self.browser.send("Page.navigate", {"url": self.base + "/auth/login"})
        await asyncio.sleep(2)
        await self.browser.javascript("localStorage.setItem('hassTokens', " + json.dumps(json.dumps({
            "hassUrl": self.base, "access_token": tokens["access_token"], "token_type": "Bearer",
            "refresh_token": tokens["refresh_token"], "expires_in": tokens["expires_in"],
            "expires": int(time.time() * 1000) + 1500 * 1000, "clientId": CLIENT_ID,
        })) + ")")
        return self.browser

    async def __aexit__(self, *unused):
        try:
            await self.browser.javascript("localStorage.removeItem('hassTokens');", wait=0)
        except Exception:
            pass
        await self.session_http.close()
        self.chrome.terminate()
        try:
            self.chrome.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.chrome.kill()
        shutil.rmtree(PROFILE, ignore_errors=True)
        return False


async def open_page(browser, page, settle=4, base=BASE):
    """Open a page of the copy and wait until the interface is connected and calm."""
    await browser.send("Page.navigate", {"url": local_base(base) + page})
    for _ in range(40):
        if await browser.javascript("Boolean(document.querySelector('home-assistant')?.hass?.connected)"):
            break
        await asyncio.sleep(0.75)
    await asyncio.sleep(settle)
