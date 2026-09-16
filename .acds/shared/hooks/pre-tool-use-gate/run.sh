#!/usr/bin/env bash
# pre-tool-use-gate: veto tool use outside the project root.
# Reads the project root from ACDS_PROJECT_ROOT (set by the harness); falls
# back to git toplevel. Idempotent, no side effects, no secrets.
set -u

root="${ACDS_PROJECT_ROOT:-$(git rev-parse --show-toplevel 2>/dev/null)}"

# No root determinable (not a git repo, env unset): allow, with a note.
if [ -z "$root" ]; then
  echo "pre-tool-use-gate: no project root detected; allowing"
  exit 0
fi

if [ "$PWD" != "$root" ] && [[ "$PWD" != "$root"/* ]]; then
  echo "BLOCKED: working directory '$PWD' is outside project root '$root'"
  exit 1
fi

exit 0
