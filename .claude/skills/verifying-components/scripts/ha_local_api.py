"""Drive a local Home Assistant copy over the REST API, signed in (technique T2).

Commands:
  states                 read the copy's sensor and binary_sensor states; attribute
                         keys that look like credentials are dropped, values are
                         truncated (a read for orientation, not an inventory)
  language [CODE]        print the copy's language; with a code, set it (core and
                         user level; entity names follow only after a restart)
  setup-form DOMAIN      open and inspect the config-flow form of a domain on this
                         copy, then close the flow: the fields and their types are
                         printed, values are not

The copy's address comes from HL_BASE (default http://localhost:8123); the test
user's credentials from HL_USER and HL_PASS — never arguments, never files inside
a repository. Refuses any non-loopback address: this drives a local test copy,
never the house, never someone else's copy. The config entries are NOT read:
they hold the keys (rule 5).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("HL_BASE", "http://localhost:8123")
CLIENT_ID = "https://example.com"


def local_base(base=BASE):
    host = urllib.parse.urlparse(base).hostname or ""
    if host not in ("localhost", "127.0.0.1", "::1"):
        raise SystemExit(f"refusing to sign in at {base!r}: a local test copy only (rules 3 and 4)")
    return base


def call(path, data=None, token=None, form=False, method=None, base=BASE):
    headers = {}
    body = None
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(base + path, data=body, headers=headers, method=method or ("POST" if data is not None else "GET"))
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode())


def login(base=BASE):
    base = local_base(base)
    user, password = os.environ.get("HL_USER"), os.environ.get("HL_PASS")
    if not user or not password:
        raise SystemExit("set HL_USER and HL_PASS (the test copy's user); the password is never an argument")
    flow = call("/auth/login_flow", {"client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID + "/cb"}, base=base)
    step = call("/auth/login_flow/" + flow["flow_id"], {"client_id": CLIENT_ID, "username": user, "password": password}, base=base)
    return call("/auth/token", {"grant_type": "authorization_code", "client_id": CLIENT_ID, "code": step["result"]}, form=True, base=base)["access_token"]


def cmd_states(args, token):
    SKIP = ("key", "token", "raw", "payload", "password", "secret")
    data = call("/api/states", token=token)
    for state in data:
        eid = state["entity_id"]
        if not eid.startswith(("sensor.", "binary_sensor.")):
            continue
        if args.skip and any(word in eid for word in args.skip.split(",")):
            continue
        attrs = state.get("attributes", {})
        keep = {}
        for k, v in attrs.items():
            if any(s in k.lower() for s in SKIP):
                continue
            text = json.dumps(v, ensure_ascii=False)
            keep[k] = v if len(text) <= 70 else text[:67] + "..."
        print("  ", eid, "=", state["state"], attrs.get("unit_of_measurement", ""), json.dumps(keep, ensure_ascii=False) if keep else "")


def cmd_language(args, token):
    config = call("/api/config", token=token)
    print("core language:", config.get("language"))
    if args.code:
        for path in ("/api/config/core", "/api/frontend/set_user_language"):
            try:
                call(path, {"language": args.code}, token=token)
                print(path, "ok")
            except urllib.error.HTTPError as err:
                print(path, "HTTP", err.code, err.read()[:160].decode("utf-8", "replace"))
        config = call("/api/config", token=token)
        print("core language now:", config.get("language"))
        print("note: entity names follow the change only after a restart of the copy")


def cmd_setup_form(args, token):
    data = call("/api/config/config_entries/flow", {"handler": args.domain}, token=token)
    print("flow:", data.get("type"), data.get("step_id"), "errors:", data.get("errors"))
    for field in data.get("data_schema", []):
        print("  field:", field.get("name"), field.get("type"), field.get("options") or field.get("default") or "")
    call("/api/config/config_entries/flow/" + data["flow_id"], token=token, method="DELETE")
    print("flow closed; no value was typed")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    states = sub.add_parser("states", help="read the copy's sensor states")
    states.add_argument("--skip", default="sun_,next,weather", help="comma-separated entity substrings to skip")
    language = sub.add_parser("language", help="print, or with a code set, the copy's language")
    language.add_argument("code", nargs="?", default=None, help="language code to set (e.g. it)")
    form = sub.add_parser("setup-form", help="inspect a domain's config-flow form, then close it — this changes the copy: it creates and deletes a configuration flow")
    form.add_argument("domain", help="the integration domain (e.g. giromilano)")
    args = parser.parse_args()
    token = login()
    {"states": cmd_states, "language": cmd_language, "setup-form": cmd_setup_form}[args.command](args, token)


if __name__ == "__main__":
    main()
