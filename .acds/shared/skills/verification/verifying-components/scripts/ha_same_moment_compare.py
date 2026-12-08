"""Compare an integration's values with its provider at the same moment (technique T4).

The recorder writes a row only when a value changes, so the age of a steady
sensor says nothing. This skeleton waits until each account's refresh-marker
entity (the one that changes at every poll) is seconds old — every value of
that account then describes that instant — reads the provider immediately
after, and compares by YOUR rules module. It prints verdicts and ages only:
`match`, `both empty`, or `DIFFERS` described by type and format, never an
amount (rule 6). Provider keys live only in whatever --provider-read runs;
this script never sees one (rule 1).

Inputs:
  --rules PATH        a Python file defining:
                        ACCOUNTS = ((name, marker_substring), ...)
                        checks(account, entities, direct)
                            -> [(label, our_value, provider_value, tolerance), ...]
                      values are numbers or None; the recipe in
                      references/recipes.md shows the shape
  --ha-read CMD       a shell command that prints the recorder snapshot (the
                      `--json` form of ha_recorder_read.py)
  --provider-read CMD a shell command, run wherever the keys live, that
                      prints the provider's answers as one JSON line (opaque
                      to this script; handed to checks())
  --fresh-seconds N   a marker older than this is not fresh (default 45)
  --deadline-seconds N  give up after this long (default 540)
"""
import argparse
import importlib.util
import json
import subprocess
import sys
import time


def run_shell(command):
    try:
        done = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        return None
    if done.returncode != 0:
        print(f"# a read failed: {done.stderr.strip()[-200:]}", file=sys.stderr)
        return None
    try:
        return json.loads(done.stdout.strip().splitlines()[-1])
    except ValueError:
        return None


def load_rules(path):
    spec = importlib.util.spec_from_file_location("compare_rules", path)
    rules = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rules)
    if not hasattr(rules, "ACCOUNTS") or not hasattr(rules, "checks"):
        raise SystemExit("the rules module must define ACCOUNTS and checks()")
    return rules


def shape(value):
    """Type and format of a value, never the value itself (rule 6)."""
    if value is None:
        return "empty"
    if isinstance(value, bool):
        return "true/false"
    if isinstance(value, (int, float)):
        return "a number"
    text = str(value)
    if text in ("unknown", "unavailable"):
        return text
    if len(text) <= 0:
        return "empty"
    return f"a {type(value).__name__} of {len(text)} characters"


def verdict(label, ours, theirs, tolerance):
    if ours is None and theirs is None:
        print(f"   {label}: both empty")
        return True
    if ours is None or theirs is None:
        print(f"   {label}: DIFFERS (home assistant {shape(ours)}, provider {shape(theirs)})")
        return False
    try:
        difference = abs(float(ours) - float(theirs))
    except (TypeError, ValueError):
        same = str(ours) == str(theirs)
        print(f"   {label}: match" if same else f"   {label}: DIFFERS (home assistant {shape(ours)}, provider {shape(theirs)})")
        return same
    if difference <= tolerance:
        print(f"   {label}: match")
        return True
    print(f"   {label}: DIFFERS (home assistant {shape(ours)}, provider {shape(theirs)}, outside a tolerance of {tolerance})")
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--rules", required=True, help="path of the rules module (ACCOUNTS + checks)")
    parser.add_argument("--ha-read", required=True, help="shell command printing the recorder snapshot JSON")
    parser.add_argument("--provider-read", required=True, help="shell command printing the provider answers JSON (runs where the keys live)")
    parser.add_argument("--fresh-seconds", type=int, default=45, help="a marker older than this is not fresh")
    parser.add_argument("--deadline-seconds", type=int, default=540, help="give up comparing after this long")
    args = parser.parse_args()

    rules = load_rules(args.rules)
    accounts = tuple(rules.ACCOUNTS)
    done = {}
    deadline = time.time() + args.deadline_seconds
    while len(done) < len(accounts) and time.time() < deadline:
        snapshot = run_shell(args.ha_read)
        if not snapshot or "entities" not in snapshot:
            time.sleep(8)
            continue
        entities, now = snapshot["entities"], snapshot.get("now", time.time())
        due = []
        for account, marker in accounts:
            if account in done:
                continue
            entry = next((item for eid, item in entities.items() if account in eid and marker in eid), None)
            if entry and entry.get("ts") and now - entry["ts"] < args.fresh_seconds:
                due.append((account, int(now - entry["ts"])))
        if not due:
            time.sleep(5)
            continue
        direct = run_shell(args.provider_read)
        if direct is None:
            time.sleep(6)
            continue
        for account, age in due:
            print(f"== {account} (refreshed {age} s before the provider was read)", flush=True)
            verdicts = [verdict(label, ours, theirs, tolerance)
                        for label, ours, theirs, tolerance in rules.checks(account, entities, direct)]
            done[account] = all(verdicts)

    for account, _marker in accounts:
        if account in done:
            print(f"{account}: {'every value matches' if done[account] else 'SOME VALUE DIFFERS'}", flush=True)
        else:
            print(f"{account}: not compared in time", flush=True)


if __name__ == "__main__":
    main()
