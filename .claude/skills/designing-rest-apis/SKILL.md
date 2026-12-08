# Designing REST APIs

Apply consistent REST conventions when creating or reviewing HTTP endpoints.
Predictability is the goal: a consumer should guess the next endpoint correctly.

## When to use this skill
- Designing or reviewing REST routes, verbs, status codes, or error shapes.
- Deciding resource naming, parameter placement, pagination, or versioning.
- Authoring/reviewing the OpenAPI contract that documents those endpoints
  (design-first, components/$ref, operation completeness) — see
  "Documenting the contract" below.
- NOT for framework controller wiring (framework docs).

## Verbs ↔ status codes
| Verb | Use | Success |
|---|---|---|
| GET | retrieve | 200 |
| POST | create | 201 (sync) / 202 (async) |
| POST | compute/process | 200 |
| PUT | replace | 200/204 |
| PATCH | partial update | 200/204 |
| DELETE | remove | 204 |

Status mapping: 400 invalid input · 401 unauthenticated · 403 unauthorized ·
404 not found · 409 conflict · 422 semantically invalid · 500 server error
(never leak internals).

## Resource naming
- Collections are **plural** nouns (`/users`, `/orders`); singletons singular.
- kebab-case paths (RFC 3986); no verbs in resource paths — express actions as
  state changes via PATCH, or a sub-resource.
- Keep path depth shallow; sub-resources nest one level.
- Never put sensitive data in a URL or query string (it lands in logs).

## Errors
Use a single structured error shape across every endpoint — e.g. RFC 7807
(`application/problem+json`: title, type, status, detail, instance), or an
equivalent `{ error: { code, message, details? } }`. Pick one and apply it
everywhere; mixed error shapes are the top consumer complaint.

## Parameters
- **Path** — resource identifiers and hierarchy only.
- **Query** — pagination, sorting, filtering (optional, with server defaults).
- **Header** — auth, metadata, content negotiation.
- **Body** — JSON by default; file uploads via multipart.

## Pagination & sorting
Page-based: a page index/number, a page size, a stable sort key+direction, and
a total count in the response so clients can page. State these as the contract;
the exact envelope field names are a per-API choice — be consistent within one
API.

## Versioning
Version explicitly (route-based `/vN/...` is the common choice). A breaking
change is a new major version; additive changes stay backward-compatible.

## Documenting the contract (OpenAPI)

When the API has a machine-readable contract, author it design-first: write the
OpenAPI description (OAD) before the implementation and treat it as a source
file (committed, reviewed, the single source of truth) — not a generated
afterthought. Validate the implementation against it in CI.

Prefer OpenAPI 3.1+. Keep the document DRY: extract every repeated schema,
parameter, response, and security scheme into `components` and reference with
`$ref` — inline duplication is the same debt as duplicated code.

| `components` section | holds |
|---|---|
| `schemas` | request/response models and shared types (ids, dates, enums) |
| `parameters` | headers / path / query params used across operations |
| `responses` | shared error responses (400, 401, 403, 500) |
| `securitySchemes` | auth definitions |

Every operation carries a `summary`, a unique `operationId`, at least one `tag`,
explicit `security`, and `responses` with at least a success and a 400 — each
with an `example`. Reuse the single error shape from *Errors* above (RFC 7807)
as a shared `components/responses` entry rather than re-declaring it per
operation. Use `type` + `format` for schema precision (`string`/`uuid`,
`string`/`date`), mark `required` explicitly, and use `enum` for fixed value
sets.

Lint and score the contract in CI with a contract linter (e.g. Spectral or
vacuum — tool choice is per-project) so completeness and `$ref` hygiene are
enforced, not hoped for. Split large documents across files with external
`$ref` when a single file grows unwieldy.

## Review checklist
- [ ] Verbs + status codes consistent with the table?
- [ ] One error shape across all endpoints?
- [ ] Plural kebab-case resource names, no verbs in paths?
- [ ] No sensitive data in URLs/query?
- [ ] Parameters in the right place (path/query/header/body)?
- [ ] Pagination exposes index/size/total + stable sort?
- [ ] Explicit versioning; breaking changes bump the major?
- [ ] OpenAPI contract authored design-first, 3.1+, committed as a source file?
- [ ] Repeated schemas/parameters/responses extracted to `components` via `$ref`?
- [ ] Every operation has summary, unique operationId, tags, security, examples?
- [ ] Contract linted/scored in CI?

Related: `applying-design-patterns` (Strategy/Factory for a growing type-dispatch
behind an endpoint). Language-specific controller wiring belongs in framework docs.
