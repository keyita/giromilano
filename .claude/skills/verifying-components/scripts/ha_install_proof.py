"""Prove an installation, read-only, from INSIDE the Home Assistant container
(technique T7).

Run it through the keeper's path — for the house that is `rtk proxy ssh …
'podman exec -i <container> python3 -' < ha_install_proof.py --domain …`, run
by the one who keeps the routers (rule 7); for a local copy a plain
`docker exec -i …` is enough. It prints counts, status codes, sizes, and the
last log lines only. The config entries are NEVER read, on the house as on a
copy: they hold the keys (rule 5) — the proof is carried by the served module,
the index page, the log, and the registered entities instead.

Checks, per domain:
  1. the static file is served at /api/<domain>/static/<file> (status,
     content type, size)
  2. the index page names the module address (the injection is there)
  3. the entity registry holds entities of the domain (count, ids)
  4. the log carries lines about the component (count + the last few,
     timestamps stripped)

To prove an UPDATE is what was reviewed: compare the served file's size and
the log lines against the same run before the change, and diff the installed
files against the checkout one by one with `LC_ALL=C` on both sides (a
checksum of a whole list can differ for the sort order alone).
"""
import argparse
import json
import re
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8123"


def get(path):
    request = urllib.request.Request(BASE + path)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.headers.get("Content-Type", ""), response.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers.get("Content-Type", ""), err.read()
    except Exception as err:  # connection problem
        return None, "", str(err).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("domain", help="the integration domain (e.g. giromilano)")
    parser.add_argument("--file", default=None, help="the static file to probe (default: <domain-with-dashes>-card.js)")
    args = parser.parse_args()
    module = args.file or (args.domain.replace("_", "-") + "-card.js")

    status, kind, body = get(f"/api/{args.domain}/static/{module}")
    print("card file:", status, "|", kind, "|", len(body), "bytes")

    status, _, body = get("/")
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)
    hits = re.findall(r"[^\"'\s]*" + re.escape(args.domain) + r"/static/[^\"'\s]*", text)
    print("index page:", status, "|", len(body), "bytes | names the card module:", bool(hits), hits[:2])

    try:
        registry = json.load(open("/config/.storage/core.entity_registry"))["data"]["entities"]
        mine = [e["entity_id"] for e in registry if e.get("platform") == args.domain]
        print("registered entities of the domain:", len(mine), "|", ", ".join(sorted(mine)[:12]))
    except Exception as err:
        print("could not read the entity registry:", type(err).__name__)

    try:
        log = open("/config/home-assistant.log", encoding="utf-8", errors="replace").read().splitlines()
        lines = [line for line in log if args.domain in line]
        print("log lines about the component:", len(lines))
        for line in lines[-8:]:
            print("  ", re.sub(r"^\S+ \S+ ", "", line)[:230])
    except Exception as err:
        print("could not read the log:", type(err).__name__)

    print("not part of this proof (rule 5): the config entries — they hold the keys")


if __name__ == "__main__":
    main()
