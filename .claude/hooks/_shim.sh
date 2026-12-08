#!/usr/bin/env bash
# ACDS hook shim (RFC-013 CH4): adapts Claude's JSON-stdin invocation to the
# canonical hook contract. Reads the JSON payload once, exports canonical env
# vars, runs the hook script, and re-wraps its stdout for reliable context
# injection. Target-agnostic hooks never see Claude's wire format.
#
# Exported contract (canonical hook env, RFC-013 CH4 / RFC-020):
#   ACDS_EVENT        canonical event name (preToolUse, sessionOpen, ...)
#   ACDS_SESSION_ID   session id from the payload
#   ACDS_TOOL_NAME    runtime tool name (PreToolUse/PostToolUse payloads)
#   ACDS_TOOL_PATH    first non-empty of tool_input.file_path / .path /
#                     .notebook_path (write target; gates key on this)
#   ACDS_PROJECT_ROOT git toplevel, else $PWD
#
# Output wrapping: plain-text stdout is documented as context for SessionStart
# (docs), but headless `-p` drops it (found live 2026-08-29). The explicit
# hookSpecificOutput.additionalContext JSON is honored in both modes, so the
# shim wraps notify-class session-hook stdout into that envelope. stderr and
# exit codes pass through untouched.
#
# Extraction is pure bash/sed (no python3): hooks must work on contractor
# boxes without python3 on PATH. LIMITATION: sed on a single line cannot
# parse JSON — nested objects containing escaped quotes, or string values
# carrying `", "`/`}}` sequences, can confuse the field match. Claude Code
# payloads are single-line compact JSON, which the patterns below handle;
# anything richer needs a real JSON parser (accept as known divergence).
#
# Fallback divergence: without python3, sessionOpen/sessionClose stdout is
# emitted as plain text instead of the hookSpecificOutput envelope (headless
# `-p` drops it). Notify-class nudges still surface in interactive sessions;
# document here rather than silently diverging.
set -u
payload="$(cat)"

# --- field extraction (single-line compact JSON; see LIMITATION above) ---
# sed grabs the value after "key": up to the closing quote. The quote before
# the key name is part of the pattern, so longer keys that merely END in the
# target name ("new_session_id") never match; greedy .* takes the LAST
# occurrence, which in Claude payloads is the intended field (tool_input
# follows tool_name).
_field() {
  printf '%s' "$payload" | sed -n 's/.*"'"$1"'"[ \t]*:[ \t]*"\([^"]*\)".*/\1/p'
}
export ACDS_EVENT="${1:-}"
export ACDS_SESSION_ID="$(_field session_id)"
export ACDS_TOOL_NAME="$(_field tool_name)"
export ACDS_TOOL_PATH="$(_field file_path)"
[ -n "$ACDS_TOOL_PATH" ] || ACDS_TOOL_PATH="$(_field path)"
[ -n "$ACDS_TOOL_PATH" ] || ACDS_TOOL_PATH="$(_field notebook_path)"
export ACDS_TOOL_PATH
export ACDS_PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || echo "$PWD")"
shift
case "$ACDS_EVENT" in
  sessionOpen|sessionClose)
    out="$("$@" 2>/dev/null)" || true
    if [ -n "$out" ]; then
      if command -v python3 >/dev/null 2>&1; then
        printf '%s' "$out" | python3 -c '
import json, sys
print(json.dumps({"hookSpecificOutput": {
    "hookEventName": "SessionStart" if __import__("os").environ.get("ACDS_EVENT") == "sessionOpen" else "SessionEnd",
    "additionalContext": sys.stdin.read(),
}}))'
      else
        # no python3 → plain text (see fallback divergence above)
        printf '%s\n' "$out"
      fi
    fi
    exit 0
    ;;
  *)
    exec "$@"
    ;;
esac
