# Intake agent and triage protocol — design spec

| Field | Value |
| --- | --- |
| Status | Proposed |
| Date | 2026-12-13 |
| Owner | maintainer (keyita) |
| Scope | Triage protocol and scheduled intake agent for GitHub-originated issues |
| Transport | `issue-sync` job in `.gitlab-ci.yml` (shipped) |
| Placement | `docs/planning/` — design doc (documentation-layout; see section 7) |

## 1. Context

### 1.1 The UX gap

A reporter files an issue on the public GitHub mirror. With only
`summary:`-at-close, a real reporter gets no signal during internal triage:
between import and close the GitHub issue is silent, so a legitimate report
looks ignored for as long as triage takes. Two decisions close the gap:

- **(a) Note-prefix relay — shipped.** The `issue-sync` job relays GitLab
  notes starting with `public:` to the GitHub issue as comments. This gives
  triage a publication channel with a built-in human veto window: nothing
  crosses to GitHub except note text explicitly marked public, and a human can
  review every note before the relay run that publishes it.
- **(b) Intake agent — specified here, not yet built.** A scheduled agent
  that operates the triage protocol: classifies incoming placeholders, drafts
  `public:` questions, applies labels, and opens MR branches, so the channel
  is fed promptly even when the maintainer is not watching the queue.

This document is the normative specification of the protocol both decisions
operate on, and of the agent that will operate it.

### 1.2 Verified facts: topology, transport, identity

- **Topology.** Authoritative private GitLab (git.olivotto.net); public
  GitHub mirror `keyita/giromilano`. The owner accepts the disclosure implied
  by `.gitlab-ci.yml`, so this document may reference the topology; it will be
  read on both sides.
- **Transport.** `.gitlab-ci.yml` job `issue-sync` (schedule and web triggers,
  `allow_failure: true`):
  - **Import** — open GitHub issues become GitLab placeholders titled
    `[gh-N] <title>` with labels `from-github` and `need-triage` (the
    queue state); import dedupes by title search.
    The job is POSIX-safe: a `printf -v` bashism that created empty
    placeholders was fixed in MR !16.
  - **Relay** — GitLab notes starting `public:` (case-insensitive, prefix
    stripped) become GitHub comments, deduped statelessly via an invisible
    HTML marker `<!-- gl-note-<note-id> -->` prepended to each comment.
    Consequence: deleting a relayed comment on GitHub removes its marker, so
    the note re-relays on the next run. GitHub-side deletion is **not** a
    "do not publish" signal.
  - **Close** — when a placeholder is closed, unpublished `public:` notes
    relay first, then a note starting `summary:` becomes the closing comment,
    then the GitHub issue is closed (`state_reason: completed`). No
    `summary:` note → fallback comment "Triaged and resolved."
- **Disclosure rule.** Only the note text after the prefix is relayed;
  nothing generated for the public side may contain GitLab URLs, hostnames, or
  topology.
- **Pipeline gates.** MRs pass gitleaks + SonarQube; `main` is protected
  (human merges). Release flow: tag → github-sync → GitHub Release → HACS
  update notification.
- **Automation identity.** Bot user `homelab-agentbot` (role Reporter, PAT
  scope `api`), token in CI variable `GITLAB_ISSUE_TOKEN`; placeholders are
  authored by the bot, not the human owner. GitHub-side comments post as the
  owner's PAT (keyita).

## 2. Decision

Adopt the label + note-prefix protocol in section 3 as the normative triage
contract for GitHub-originated issues, and build — deliberately, when volume
justifies it — an Orca-harness scheduled intake agent to section 4's
specification. The agent's only publication path is `public:`/`summary:`
notes: it never writes to GitHub, never closes a placeholder, never edits or
deletes a note, never pushes to `main`.

## 3. Triage protocol contract (normative)

### 3.1 Labels on GitLab placeholders

| Label | Meaning | Set by |
| --- | --- | --- |
| `from-github` | Placeholder imported from the public GitHub mirror (exists today; applied at import) | `issue-sync` import |
| `need-triage` | Imported and not yet classified (exists today; applied at import) | `issue-sync` import |
| `needs-reporter` | Waiting on reporter input; a `public:` question has been posted | Triage — human today, agent when built |
| `need-human` | Requires human judgment: design, scope, moderation | Triage — human today, agent when built |

### 3.2 Note prefixes

| Prefix | Semantics |
| --- | --- |
| `public:` | Publish the note text verbatim to the GitHub issue as a comment (case-insensitive; prefix stripped; deduped by note id) |
| `summary:` | Closing recap: published as the closing comment, then the GitHub issue is closed |

### 3.3 State semantics

| Placeholder state | Meaning |
| --- | --- |
| Open + `need-triage` | Imported and not yet classified — awaiting classification |
| Open + `needs-reporter` | Ball is with the reporter |
| Open + `need-human` | Waiting on human judgment |
| Closed | Resolved (GitHub mirrors the close) |

Classification **replaces** `need-triage` — with `needs-reporter` or
`need-human` — and removes it outright for the `work` outcome.

`need-human` is a judgment flag, not a queue state: the placeholder stays in
queue until a human acts on it.

## 4. Intake agent specification

### 4.1 Harness and cadence

An Orca-harness scheduled agent; daily cadence suggested. Cadence is a knob,
not a contract — it can be tightened without touching the protocol — but it
should leave a review window before the next `issue-sync` relay run.

### 4.2 Identity and permissions

- GitLab API as `homelab-agentbot`: read placeholders and notes, write notes
  and labels.
- **No GitHub-side API writes.** All public words flow exclusively through
  `public:`/`summary:` notes, so the human retains a veto window before each
  relay run.
- **No `main` pushes, ever.**

### 4.3 Classification — three outcomes per open placeholder

| Outcome | Condition | Agent action | Label transition |
| --- | --- | --- | --- |
| `needs-reporter` | Missing reproduction steps, version, or logs | Label; draft a `public:` question for the reporter | `need-triage` → `needs-reporter` |
| `work` | Reproducible and scoped | Open an MR branch per the repo flow; gates + human merge apply; never self-merge | `need-triage` removed |
| `need-human` | Requires human judgment: design, scope, moderation | Label and stop | `need-triage` → `need-human` |

### 4.4 Autonomy envelope

May:

- add labels;
- add notes;
- open MR branches.

May not:

- close placeholders — close is a human decision carrying the `summary:`;
- modify or delete existing notes;
- touch GitHub directly.

### 4.5 Edge cases and known behavior

- **Re-relay after GitHub-side deletion.** Expected behavior: deleting a
  relayed comment on GitHub removes its marker and the note re-relays on the
  next run. To withhold a note, a human edits or removes it on GitLab before
  the relay run; deleting on GitHub is not a "do not publish" signal.
- **Note edited after relay.** The edit surfaces as a new note id and is
  published again as a fresh comment. Known, accepted behavior.
- **Low volume today.** One issue, our own. The agent is deliberately not
  rushed; the labels alone already make manual triage protocol-expressible
  meanwhile.

## 5. Alternatives considered

| Option | Verdict | Reason |
| --- | --- | --- |
| (a) Manual triage only | Accepted interim state | Labels alone already make manual triage protocol-expressible; at today's volume automation buys little, and this remains the fallback if the agent is never built. |
| (b) LLM classification embedded in CI | Rejected | Agents don't belong in a stateless CI job: `issue-sync` is a deterministic transport and stays one; triage judgment belongs in a reviewable scheduled run, not a pipeline side-effect. |
| (c) Agent writing GitHub directly | Rejected | Bypasses the human veto window and the single-channel disclosure rule — only relayed note text crosses the boundary. |

## 6. Delivery and acceptance

- **Labels exist** on GitLab placeholders: `from-github` and `need-triage`
  are applied at import by `issue-sync`; `needs-reporter` and `need-human`
  are created and applicable before the agent goes live.
- **Observable behavior is limited to labels and notes** on the placeholder.
  The `work` outcome's MR branch is the one write outside that surface; it
  follows the repo flow — gates (gitleaks, SonarQube) and human merge — and is
  never self-merged.
- **Two-week review window.** For the first two weeks after go-live, the owner
  reviews every agent-produced `public:` note before its relay run; the
  schedule window between the agent's run and the next `issue-sync` run is the
  control.

## 7. Constraints cited

- **Project security policy — least privilege.** The automation identity is
  bot user `homelab-agentbot` with role Reporter and PAT scope `api`; its
  token is the CI variable `GITLAB_ISSUE_TOKEN` (credentials arrive via
  environment, never in code or config). The agent inherits this identity and
  holds no GitHub credential at all.
- **documentation-layout.** This document's placement: `docs/planning/`, the
  planning area — a design doc for the intake feature, referenced from the
  feature's planning artifacts when they exist.
- **repo-carried-state.** The protocol knowledge lives in this repository, not
  in the Orca configuration alone: the Orca config is a harness-local
  instantiation of this spec, projected from it and never the source of truth.

## References

- `.gitlab-ci.yml`, job `issue-sync` — the implemented transport (import,
  relay, close-sync).
- MR !16 — POSIX fix for the `printf -v` bashism in placeholder creation.
