"""Drive a local Home Assistant copy over the WebSocket API, signed in (technique T2).

The WebSocket is where the API has no REST form: the copy's language, the
served translations of a component, the entity registry, the dashboards.

Commands:
  language CODE                      set the copy's language (core and user level)
  translations DOMAIN [LANG]         print a component's strings as the copy serves them
  registry DOMAIN                    list the domain's registered entities: entity id,
                                     translation key, and a masked unique_id — values
                                     of credentials are not printed
  dashboard URL_PATH CARD_TAG ENTITY [--title T]
                                     create or update a side dashboard that shows your
                                     card for each --entity (repeatable), then read the
                                     configuration back: a write that succeeds is not a
                                     result

The copy's address comes from HL_BASE (default http://localhost:8123); the test
user's credentials from HL_USER and HL_PASS. Refuses any non-loopback address:
this drives a local test copy, never the house, never someone else's copy.

Run with a Python that has aiohttp.
"""
import argparse
import asyncio
import json
import os
import urllib.error
import urllib.parse
import urllib.request

import aiohttp

BASE = os.environ.get("HL_BASE", "http://localhost:8123")
CLIENT_ID = "https://example.com"


def local_base(base=BASE):
    host = urllib.parse.urlparse(base).hostname or ""
    if host not in ("localhost", "127.0.0.1", "::1"):
        raise SystemExit(f"refusing to sign in at {base!r}: a local test copy only (rules 3 and 4)")
    return base


def login(base=BASE):
    base = local_base(base)
    user, password = os.environ.get("HL_USER"), os.environ.get("HL_PASS")
    if not user or not password:
        raise SystemExit("set HL_USER and HL_PASS (the test copy's user); the password is never an argument")
    body = urllib.parse.urlencode({"grant_type": "authorization_code", "client_id": CLIENT_ID, "code": flow_result(base, user, password)}).encode()
    request = urllib.request.Request(base + "/auth/token", data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode())["access_token"]


def flow_result(base, user, password):
    def call(path, data):
        request = urllib.request.Request(base + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.loads(response.read().decode())

    flow = call("/auth/login_flow", {"client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID + "/cb"})
    step = call("/auth/login_flow/" + flow["flow_id"], {"client_id": CLIENT_ID, "username": user, "password": password})
    return step["result"]


async def ws_session(token, base=BASE):
    """Open an authenticated WebSocket; yields it with a running command id."""
    session = aiohttp.ClientSession()
    ws = await session.ws_connect(base + "/api/websocket")
    await ws.receive_json()
    await ws.send_json({"type": "auth", "access_token": token})
    auth = await ws.receive_json()
    if auth.get("type") != "auth_ok":
        raise RuntimeError("the socket refused the session")
    return session, ws


async def ws_command(ws, number, **payload):
    await ws.send_json({"id": number, "type": payload.pop("type"), **payload})
    answer = await ws.receive_json()
    if not answer.get("success"):
        raise RuntimeError(f"command {number}: {answer.get('error')}")
    return answer.get("result")


async def cmd_language(args):
    token = login()
    session, ws = await ws_session(token)
    try:
        for number, command in enumerate(("config/core/update", "frontend/set_user_language"), start=1):
            await ws.send_json({"id": number, "type": command, "language": args.code})
            answer = await ws.receive_json()
            print(command, "->", answer.get("type"), "success" if answer.get("success") else answer)
        core = await ws_command(ws, 3, type="config/core/get")
        print("core language now:", (core or {}).get("language"))
        print("note: entity names follow the change only after a restart of the copy")
    finally:
        await session.close()


async def cmd_translations(args):
    token = login()
    language = args.language or "en"
    requests = [
        {"language": language, "category": "entity", "integration": [args.domain]},
        {"language": language, "category": "options", "integration": [args.domain], "config_flow": True},
        {"language": language, "category": "config", "integration": [args.domain], "config_flow": True},
    ]
    session, ws = await ws_session(token)
    try:
        for number, request in enumerate(requests, start=1):
            await ws.send_json({"id": number, "type": "frontend/get_translations", **request})
            answer = await ws.receive_json()
            resources = (answer.get("result") or {}).get("resources") or {}
            print("==", request["category"], "| strings:", len(resources))
            for key in sorted(resources):
                print("  ", key, "=", resources[key])
    finally:
        await session.close()


async def cmd_registry(args):
    token = login()
    session, ws = await ws_session(token)
    try:
        result = await ws_command(ws, 1, type="config/entity_registry/list", domain=args.domain)
        for item in sorted(result or [], key=lambda e: e["entity_id"]):
            if item.get("platform") != args.domain:
                continue
            parts = (item.get("unique_id") or "").split("-")
            tail = parts[-1] if parts else ""
            head = "-".join(parts[:-1])
            print("  ", item["entity_id"], "| key:", item.get("translation_key"),
                  "| unique_id:", (head[:4] + "…" + str(len(head))) if head else "", "-", tail,
                  "| original_name:", item.get("original_name"), "| orphan:", item.get("orphaned"))
    finally:
        await session.close()


async def cmd_dashboard(args):
    token = login()
    cards = [{"type": f"custom:{args.card_tag}", "entity": entity} for entity in args.entity]
    config = {"title": args.title, "views": [{"title": args.title, "type": "masonry", "cards": [{"type": "grid", "columns": 2, "square": False, "cards": cards}]}]}
    session, ws = await ws_session(token)
    try:
        listing = await ws_command(ws, 1, type="lovelace/dashboards/list")
        known = [d for d in listing or [] if d.get("url_path") == args.url_path]
        if not known:
            await ws_command(ws, 2, type="lovelace/dashboards/create", title=args.title, icon="mdi:card-multiple-outline",
                             require_admin=False, show_in_sidebar=True, mode="storage", url_path=args.url_path)
            print("dashboard created:", args.url_path)
        await ws_command(ws, 3, type="lovelace/config/save", url_path=args.url_path, config=config)
        print("save: ok")
        # a write that succeeds is not a result: read it back
        result = await ws_command(ws, 4, type="lovelace/config", url_path=args.url_path)
        saved = result.get("config", result) if isinstance(result, dict) else {}
        inner = ((saved.get("views") or [{}])[0].get("cards") or [{}])[0].get("cards") or []
        types = [c.get("type") for c in inner]
        entities = [c.get("entity") for c in inner]
        print("read back: views:", len(saved.get("views") or []),
              "| cards kept their type:", types == [f"custom:{args.card_tag}"] * len(cards),
              "| entities kept:", sorted(e for e in entities if e) == sorted(args.entity))
    finally:
        await session.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    language = sub.add_parser("language", help="set the copy's language")
    language.add_argument("code", help="language code (e.g. it)")
    translations = sub.add_parser("translations", help="print a component's served strings")
    translations.add_argument("domain", help="the integration domain")
    translations.add_argument("language", nargs="?", default=None, help="language code (default: en)")
    registry = sub.add_parser("registry", help="list a domain's registered entities")
    registry.add_argument("domain", help="the integration domain")
    dashboard = sub.add_parser("dashboard", help="write a side dashboard with your card, and read it back")
    dashboard.add_argument("url_path", help="url path of the side dashboard (e.g. verify-card)")
    dashboard.add_argument("card_tag", help="your card's custom-element tag")
    dashboard.add_argument("--entity", action="append", required=True, help="entity to show; repeatable")
    dashboard.add_argument("--title", default="Verify card", help="title of the dashboard")
    args = parser.parse_args()
    runner = {"language": cmd_language, "translations": cmd_translations, "registry": cmd_registry, "dashboard": cmd_dashboard}[args.command]
    asyncio.run(runner(args))


if __name__ == "__main__":
    main()
