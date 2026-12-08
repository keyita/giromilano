"""Read the recorder of a Home Assistant installation, read-only, without a token
(technique T3).

The reader goes by standard input into the Home Assistant container and opens the
recorder database with `mode=ro`. It prints, per matching entity: the entity id,
the state as presence (or `unknown`/`unavailable` as-is), the age of the last
update, and the attribute NAMES — never values, never amounts (rule 6). The
config entries are never read anywhere: they hold the keys (rule 5).

The container is reached through the command given with --via, whose words
replace the inner Python's stdin, e.g.:

  ha_recorder_read.py --via "docker exec -i ha-local-mycopy python3 -"

A remote host goes through the keeper's proxy, and only the keeper runs it
(rule 7): any --via that mentions ssh MUST be `rtk proxy ssh …` AND the run
must pass --keeper-go, or the script refuses. Reading is still read-only;
the owner's go (rule 3) is needed only for restarts and installations.

Modes:
  default  one line per entity: id | presence | age s | attribute names
  --json   {"now": <epoch s>, "entities": {id: {state, attributes, ts}}} — the
           machine form the same-moment skeleton (T4) consumes
"""
import argparse
import datetime as dt
import json
import shlex
import subprocess
import sys
import time

READER = r'''
import json, sqlite3, sys, time, zlib
con = sqlite3.connect("file:/config/home-assistant_v2.db?mode=ro", uri=True, timeout=10)
rows = con.execute("""
    select m.entity_id, s.state, a.shared_attrs, s.last_updated_ts
    from states s
    join states_meta m on m.metadata_id = s.metadata_id
    left join state_attributes a on a.attributes_id = s.attributes_id
    where s.state_id = (select max(state_id) from states where metadata_id = m.metadata_id)
""").fetchall()
out = {"now": time.time(), "entities": {}}
for entity_id, state, attributes, ts in rows:
    if not any(word in entity_id for word in MATCH) or any(word in entity_id for word in SKIP):
        continue
    if isinstance(attributes, bytes):
        try:
            attributes = attributes.decode()
        except UnicodeDecodeError:
            attributes = zlib.decompress(attributes).decode()
    try:
        attributes = json.loads(attributes) if attributes else {}
    except ValueError:
        attributes = {}
    out["entities"][entity_id] = {"state": state, "attributes": attributes, "ts": ts}
print(json.dumps(out))
'''


def via_command(args):
    words = shlex.split(args.via)
    if not words:
        raise SystemExit("--via needs the command that runs python inside the container")
    if "ssh" in words:
        if "rtk" not in words or "proxy" not in words:
            raise SystemExit("refusing: a remote read goes through `rtk proxy ssh` only (rule 7)")
        if not args.keeper_go:
            raise SystemExit("refusing: a remote read needs --keeper-go — the routers are reached only by the one who keeps them (rule 7)")
    return words


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--via", required=True, help="command that runs `python3 -` inside the Home Assistant container (its stdin is the reader)")
    parser.add_argument("--match", required=True, help="comma-separated substrings: read only entities matching one of them")
    parser.add_argument("--skip", default="backup", help="comma-separated substrings to exclude (default: backup)")
    parser.add_argument("--json", action="store_true", help="print the machine form for the T4 skeleton — attribute values included, real numbers: delete this output after use; a comparison prints verdicts, not amounts")
    parser.add_argument("--keeper-go", action="store_true", help="explicit acknowledgment by the keeper of the routers, required for any ssh --via (rule 7)")
    args = parser.parse_args()

    reader = ("MATCH = " + repr([w for w in args.match.split(",") if w]) + "\n" +
              "SKIP = " + repr([w for w in args.skip.split(",") if w]) + "\n" + READER)
    try:
        done = subprocess.run(via_command(args), input=reader, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        raise SystemExit("the read timed out")
    if done.returncode != 0:
        raise SystemExit("the read failed (read the path and the error before suspecting the device):\n" + done.stderr[-400:])
    snapshot = json.loads(done.stdout.strip().splitlines()[-1])

    if args.json:
        print(json.dumps(snapshot))
        return
    now = snapshot["now"]
    for entity_id, item in sorted(snapshot["entities"].items()):
        state = item["state"]
        presence = "state present" if state not in ("unknown", "unavailable") else state
        age = int(now - item["ts"]) if item.get("ts") else -1
        names = ",".join(sorted(k for k in item["attributes"] if k not in ("icon", "friendly_name", "state_class")))
        print(entity_id, "|", presence, "|", f"updated {age} s ago", "|", names)
    print(f"# {len(snapshot['entities'])} entities | a steady sensor's age says nothing: its row is written only when the value changes (use the T4 skeleton for a same-moment read)")


if __name__ == "__main__":
    main()
