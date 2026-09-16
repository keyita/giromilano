#!/usr/bin/env bash
# stop-cleanup: notify-class hook; never blocks. Removes stale temp files
# under .acds/tmp (files only; the directory itself is never removed).
# Idempotent, sub-second, no secrets.
set -u

tmp=".acds/tmp"

if [ -d "$tmp" ]; then
  find "$tmp" -type f -delete
fi

exit 0
