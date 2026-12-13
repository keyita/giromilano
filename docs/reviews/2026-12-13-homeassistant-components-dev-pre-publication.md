# Pre-publication review: homeassistant-components-dev (ha-local)

| Field | Value |
| --- | --- |
| Date | 2026-12-12 / 2026-12-13 |
| Status | accepted / landed 2026-12-13 |
| Source | pre-publication privacy audit (architect) + independent verification gate (tester) |
| Target | `homeassistant-components-dev` (`ha-local`) — GitLab primary `git.olivotto.net/homeassistant/homeassistant-components-dev`, public mirror [keyita/homeassistant-components-dev](https://github.com/keyita/homeassistant-components-dev) |

## Context

The sibling `ha-local` tool (the engine behind this repo's `cmd/run`) went public on
GitHub on 2026-12-13. Before publication a privacy audit ran over its repository and
full history (architect); an independent gate re-verified every finding against the
rewritten result (tester). This is the record of both passes.

## Findings

| ID | Finding | Verdict |
| --- | --- | --- |
| F1 | Employer identity on commit `1db1458` (blocker) | RESOLVED — history rewrite (mailmap → keyita) |
| F2 | Already-public identities | accepted |
| F3 | `.gitmodules` loyaltycards URL | RESOLVED — `src/` path and `.gitmodules` removed |
| F4 | loyaltycards name | RESOLVED — generic names in HEAD; replace-text pass for history |
| F5 / F6 / F7 / F9 / F10 / F12 / F13 | ha-config name; ACDS catalog URLs (verified already public in giromilano HEAD); ACDS steering refs; old paths; session-cookie prose; prod version; TZ | accepted per owner decision |
| F8 | Paths | RESOLVED — generalized |
| F11 | Stale cookie line | RESOLVED — reworded to anonymous-first reality |
| F14 | No LICENSE | RESOLVED — Apache-2.0, Copyright 2025-2026 keyita |
| F15 | `.gitignore` | RESOLVED |
| F16 | Description / topics | RESOLVED at recreate |
| F17 | ACDS / `.claude` tracked in the public repo | kept per owner decision |
| F18 | `.serena` | clean |

## Verification gate additions (tester)

- `src/giromilano` gitlinks present in 8 commits — 3 SHAs reaching into giromilano
  history — removed together with the `src/` path.
- Historical path `.dev/docker/docker-compose-loyaltycards.yml` renamed in the
  path-rename pass.
- Merge-commit blobs scanned separately (gitleaks over stdin): clean.
- Final scan: gitleaks v8.30.1 over full history — no leaks. Gate verdict: **GO**.

## Disposition

- Local rewrite: 19 commits; tip `f8f9555`, tip tree
  `b452e0293ded4e0d7fec95e25e278d68b2767706`. Two commits pruned as empty
  (gitlink-bump-only; `.gitmodules`-only).
- Backup mirror `homeassistant-components-dev.backup-2026-12-13.git` retained until
  the owner deletes it.
- GitLab project id 25: `main` protected — push 0 / merge 30 / no force-push.
- GitHub repository recreated PUBLIC on 2026-12-13.
- `Key` → `keyita` identity normalization applied across the rewritten history.
