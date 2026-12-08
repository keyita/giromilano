# Handling Office Documents

Produce or manipulate `.docx`, `.xlsx`, `.pdf`, or `.pptx` **correctly** by
acquiring a real document-handling capability first — these binary formats
(OOXML ZIP archives, the PDF object model) are not editable as plain text, and
improvising with string manipulation corrupts them. This skill is about
*getting the capability in place*, not re-teaching the formats.

## When to use
A task's input or deliverable is a Word, Excel, PDF, or PowerPoint file:
create, read, extract, edit, convert, fill a form, merge/split. Reach for this
the moment such a file appears, before writing any manipulation code.

Not for: plain-text/markdown/CSV work (handle directly), or deciding document
*content* (that is the task, not the format capability).

## Method

### 1. Probe for an existing capability first
Run `acds.behaviour.capability-probing`: does the session already expose a
document-processing capability (an installed skill, an MCP document server, a
library already in the project)? If yes, use it and skip to step 3. A
capability you already have is not one to acquire.

### 2. If absent, acquire one — the user installs, you never self-install
Document-handling competence is acquired, not improvised. Name the options to
the user by provider class; installing is their act (per `capability-probing`'s
suggest-don't-install rule):

- **A packaged document skill** via the vendor-neutral skills CLI
  (`npx skills add <publisher>/<repo>` installs into many agent runtimes) — the
  portable path when a published skill covers the format.
- **A runtime-native skill package** where the runtime has one. Example:
  Claude Code's document-skills plugin
  (`/plugin install document-skills@anthropic-agent-skills`). These are
  **source-available, not open source** — © the vendor, used under the user's
  agreement with that vendor. Name the install path; never copy the skill's
  content into this project (its licence forbids derivative works and
  redistribution — that is why this skill ships a pointer, not the skill).
- **Direct open libraries** as the always-available fallback, used from the
  project's own code: `python-docx` (docx), `openpyxl` (xlsx), `pypdf` /
  `pdfplumber` (pdf), `python-pptx` (pptx), or the ecosystem equivalents in the
  project's language. These are open-licensed and carry no acquisition gate.

Pick by what the task needs and what the runtime supports; state which option
you are recommending and why.

### 3. Do the work through the acquired capability
Operate the file through the installed skill, server, or library — never by
hand-editing the archive bytes. Validate the output by opening/parsing it, not
by trusting the write succeeded. For OOXML, round-trip through the library's own
open/save; for PDF, verify the object you intended (text, form field, page)
is actually present in the result.

## Licence boundary (why this skill exists in this shape)
The best document skills in the ecosystem are vendor-proprietary
(source-available, all-rights-reserved, no derivative works). This skill
therefore never bundles or paraphrases their content; it routes the agent to
acquire them from their licensed source at use-time, so the proprietary
material is operated under the user's own vendor agreement and never enters
this (open-licensed) catalog. When no licensed skill fits, the open libraries
in step 2 are the unencumbered path.

## Failure modes
- Editing a `.docx`/`.xlsx`/`.pptx` as if it were text, or patching PDF bytes —
  silent corruption.
- Copying a proprietary document skill's content into the project to "have it
  locally" — a licence violation; install from its source instead.
- Self-installing a package or plugin instead of recommending it to the user.
- Skipping the capability probe and reaching for a heavy install when the
  project already has a usable library.
- Trusting the write without opening/parsing the result to confirm it.
