---
artifact: project.steering.private-public-mirror
kind: artifact
diff: "---\nid: project.steering.private-public-mirror\nkind: steering\nversion: 0.1.0\n\
  owner: project\ntitle: Private Origin, Public Mirror\ndescription: \"Always-on governance\
  \ for this repo's two-remote model: the GitLab origin is private but the GitHub\
  \ mirror is public, so every committed byte is public; never commit secrets or owner-only\
  \ state, never rewrite published history, push only main plus tags through CI, and\
  \ treat CI variables as credentials; keywords: public mirror, secret, token, credential,\
  \ private, rewrite history, force push, owner-only state.\"\nlicense: Apache-2.0\n\
  lifecycle: experimental\nscope: project\ninclusion: always\n---\n# Private Origin,\
  \ Public Mirror\n\nThis repo has a private GitLab origin and a **public** GitHub\
  \ mirror\n(`keyita/giromilano`). The mirror makes every committed byte world-readable.\
  \ These\nconstraints are always on:\n\n1. **Assume everything you commit is public.**\
  \ Never commit a secret, token, credential,\n   API key, `.env`, personal data,\
  \ or a URL carrying a token — including inside\n   `.gitlab-ci.yml`, workflow files,\
  \ test fixtures, logs, or example configs. Reference CI\n   variables (`${GITHUB_RELEASE_PAT}`,\
  \ `${GITLAB_ISSUE_TOKEN}`), never literals.\n2. **No owner-only state in the repo.**\
  \ Machine paths, personal clones, local catalog\n   overrides and other workstation-specific\
  \ values belong in the Workspace or your shell\n   environment, not in committed\
  \ files (the Manifest's `acds-core` `path://` is the one\n   engine-bootstrap exception).\n\
  3. **Never rewrite published history.** No force-push, no rebase/amend of commits\
  \ already on\n   the origin or mirror. Once it is public it is leaked; rotate the\
  \ credential instead of\n   pretending deletion helps.\n4. **Respect the one-way\
  \ mirror.** CI pushes only `main` and tags to GitHub. Do not push\n   feature branches\
  \ or force-push the mirror by hand.\n5. **Tagging is the release act.** Releases\
  \ are tag-driven (`github-sync` dispatches the\n   GitHub release workflow). Cut\
  \ tags from the main tip only; never re-tag.\n6. **Commit discipline is a leak control.**\
  \ Conventional commits plus small, reviewable\n   commits keep secrets and accidental\
  \ files visible in review before they reach the mirror.\n"
rationale: 'Always-on steering for the private-origin/public-mirror model: assume
  every commit is public, no secrets, no history rewrites, push main+tags only via
  CI, tag-driven releases. Prevents the highest-severity failure in this repo (token
  leak to the public GitHub mirror).'
confidence: 0.78
---

## What it is

An always-on **steering** artifact for the two-remote governance of this repo: private GitLab
origin, public GitHub mirror. Projected to
`.claude/rules/private-public-mirror.md`.

## Why not already covered

`acds.policy.security` is a generic baseline (secrets handling, dependency additions, input
handling, auth) and is projected because the declared agents compose it. It does not know
this repo has a **public mirror**, which changes the risk model: an accidental secret is not
a private mistake, it is a disclosure, and history rewriting does not undo it. The mirror
push rules (`main` + tags only) and the tag-driven release flow are repo facts that appear
nowhere in the catalog.

## Concrete failure it prevents

The single highest-severity failure available in this repo: an agent (or a `printf`ed CI
description, a fixture, a debug log) commits a token — `${GITHUB_RELEASE_PAT}` is already
interpolated in `.gitlab-ci.yml` copy-paste territory — and CI mirrors it to the public
GitHub repo. This steering makes "assume public" and "rotate, don't rewrite" explicit at the
point of every edit.

## Placement and wiring

Project-local (`project.steering.private-public-mirror`) — repo-specific by construction.
Wire via `steering.required` in `acds.yaml`, or compose it on `backend`/`architect` (the
agents that touch CI files).

## Confidence

0.78 — the mirror, its public visibility, and the CI push rules are directly observable in
`.gitlab-ci.yml` / `.github/workflows/`. The rule wording is editorial; the risk is real.
