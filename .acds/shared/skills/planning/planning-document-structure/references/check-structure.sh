#!/bin/sh
# check-structure.sh — the enforceable half of acds.policy.planning-traceability.
# Frontmatter parse + glob walk over the planning-document hierarchy
# (roadmap row → epic → feature → story/task/enabler → slice) until a rule
# evaluator lands in the engine.
#
# Usage:   sh references/check-structure.sh     (from the repo root)
#          ACDS_PLANNING_DIR=<dir> sh check-structure.sh
# POSIX sh; find/grep/awk/tr only. Exit 0 = clean (warnings allowed);
# exit 1 = hard violations, listed with their check ids.
set -u

PLANNING_DIR="${ACDS_PLANNING_DIR:-docs/planning}"
violations=0
warnings=0

fail() { printf '%s: %s\n' "$1" "$2"; violations=$((violations + 1)); }
warn() { printf 'WARN %s: %s\n' "$1" "$2"; warnings=$((warnings + 1)); }

if [ ! -d "$PLANNING_DIR" ]; then
    echo "no planning docs under $PLANNING_DIR — nothing to check"
    exit 0
fi

# fm_field <file> <key> — print the frontmatter value of key ('' if absent).
fm_field() {
    awk -v k="$2" '
        NR == 1 { if ($0 != "---") exit; next }
        $0 == "---" { exit }
        index($0, k ":") == 1 { sub("^" k ":[ ]*", ""); print; exit }
    ' "$1"
}

# fm_has <file> <key> — succeed when the frontmatter declares key at all.
fm_has() {
    fm_field "$1" "$2" | grep -q .
}

# list_count <value> — 0 for empty/absent/[]; 1 for a scalar; n for a flow list.
list_count() {
    v=$(printf '%s' "$1" | tr -d ' ')
    case "$v" in
        "" | "-" | "[]") echo 0 ;;
        \[*\])
            inner=${v#[}; inner=${inner%]}
            if [ -z "$inner" ]; then echo 0
            else echo $(($(printf '%s' "$inner" | tr -cd ',' | wc -c) + 1))
            fi ;;
        *) echo 1 ;;
    esac
}

has_section() { grep -q "^## *$2" "$1"; }

# id_on_disk <id> — some planning file is named <id>-*.md or <id>.md.
id_on_disk() {
    [ -n "$(find "$PLANNING_DIR" \( -name "$1-*.md" -o -name "$1.md" \) -type f -print -quit)" ]
}

NEWLINE='
'
epics=$(find "$PLANNING_DIR" -maxdepth 1 -name 'E-*.md' -type f | sort)
features=$(find "$PLANNING_DIR" -name 'F-*.md' -type f | sort)
stories=$(find "$PLANNING_DIR" -name 'S-*.md' -type f | sort)
tasks=$(find "$PLANNING_DIR" -name 'T-*.md' -type f | sort)
enablers=$(find "$PLANNING_DIR" -name 'EN-*.md' -type f | sort)
slices=$(find "$PLANNING_DIR" -name 'SL-*.md' -type f | sort)

IFS="$NEWLINE"

for f in $epics; do
    grep -q 'Roadmap row:' "$f" || warn roadmap-row-cited "$f (no Roadmap row line)"
done

for f in $features; do
    n=$(list_count "$(fm_field "$f" epic)")
    [ "$n" -eq 1 ] || fail one-epic-per-feature "$f (found $n epic field(s))"
    has_section "$f" 'Acceptance' || fail feature-has-acceptance "$f"
    eid=$(fm_field "$f" epic | tr -d '[]')
    [ -z "$eid" ] || id_on_disk "$eid" || fail dangling-parent "$f (epic $eid not on disk)"
done

for f in $stories; do
    fid=$(fm_field "$f" feature | tr -d '[]')
    [ -z "$fid" ] || id_on_disk "$fid" || fail dangling-parent "$f (feature $fid not on disk)"
done

for f in $tasks; do
    n=$(list_count "$(fm_field "$f" traces)")
    [ "$n" -ge 1 ] || fail task-traces-to-story "$f (traces empty or absent)"
    fid=$(fm_field "$f" feature | tr -d '[]')
    [ -z "$fid" ] || id_on_disk "$fid" || fail dangling-parent "$f (feature $fid not on disk)"
done

for f in $enablers; do
    fm_has "$f" traces || fail enabler-traces-declared "$f (traces must be declared, even empty)"
    n=$(list_count "$(fm_field "$f" enables)")
    [ "$n" -ge 1 ] || fail enabler-enables-something "$f"
    fid=$(fm_field "$f" feature | tr -d '[]')
    [ -z "$fid" ] || id_on_disk "$fid" || fail dangling-parent "$f (feature $fid not on disk)"
done

for f in $slices; do
    has_section "$f" 'Acceptance' || fail slice-has-acceptance "$f"
    fid=$(fm_field "$f" feature | tr -d '[]')
    [ -z "$fid" ] || id_on_disk "$fid" || fail dangling-parent "$f (feature $fid not on disk)"
done

unset IFS

echo "checked $PLANNING_DIR: $violations violation(s), $warnings warning(s)"
[ "$violations" -eq 0 ]
