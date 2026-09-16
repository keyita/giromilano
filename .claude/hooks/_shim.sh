#!/usr/bin/env bash
# ACDS hook shim (RFC-013 CH4): adapts Claude's JSON-stdin invocation to the
# canonical hook contract. Reads the JSON payload once, exports canonical env
# vars, runs the hook script, and re-wraps its stdout for reliable context
# injection. Target-agnostic hooks never see Claude's wire format.
#
# Output wrapping: plain-text stdout is documented as context for SessionStart
# (docs), but headless `-p` drops it (found live 2026-08-29). The explicit
# hookSpecificOutput.additionalContext JSON is honored in both modes, so the
# shim wraps notify-class session-hook stdout into that envelope. stderr and
# exit codes pass through untouched.
set -u
payload="$(cat)"
export ACDS_EVENT="${1:-}"
export ACDS_SESSION_ID="$(printf '%s' "$payload" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("session_id",""))' 2>/dev/null || true)"
export ACDS_TOOL_NAME="$(printf '%s' "$payload" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_name",""))' 2>/dev/null || true)"
export ACDS_PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || echo "$PWD")"
shift
case "$ACDS_EVENT" in
  sessionOpen|sessionClose)
    out="$("$@" 2>/dev/null)" || true
    if [ -n "$out" ]; then
      printf '%s' "$out" | python3 -c '
import json, sys
print(json.dumps({"hookSpecificOutput": {
    "hookEventName": "SessionStart" if __import__("os").environ.get("ACDS_EVENT") == "sessionOpen" else "SessionEnd",
    "additionalContext": sys.stdin.read(),
}}))'
    fi
    exit 0
    ;;
  *)
    exec "$@"
    ;;
esac
