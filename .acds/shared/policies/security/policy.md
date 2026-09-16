# Security Policy

Baseline constraints every change MUST satisfy. Not aspirational: these are
checkable rules, enforced at review and by the `checks` block below.

## Constraints

1. **No secrets in code or config.** Credentials, tokens, and keys never
   appear in source, tests, fixtures, or logs — they arrive via environment
   interpolation (`${VAR}`) or a secrets store.
2. **Dependencies are justified and pinned.** A new dependency states what
   it replaces and its maintenance status; lockfiles are committed.
3. **Input at trust boundaries is validated.** Every external input
   (HTTP, CLI args, files, messages) is validated before use; output
   crossing a boundary is encoded for it.
4. **Least privilege by default.** New code requests the narrowest
   permissions that work; broad grants need explicit justification.
5. **Errors fail closed.** On auth/validation failure, deny and log —
   never "warn and continue".

## Checks

Machine-validatable expressions of the constraints (evaluated by the
Resolver / `acds validate` where tooling supports it):

```yaml
checks:
  - id: no-plaintext-secrets
    rule: not exists(patterns: ["AKIA[0-9A-Z]{16}", "-----BEGIN.*PRIVATE KEY"])
  - id: env-interpolation-only
    rule: not exists(field: env, pattern: "(?i)(password|token|secret)\\s*[:=]\\s*['\"][^${]")
  - id: lockfile-committed
    rule: exists(paths: ["package-lock.json", "Cargo.lock", "poetry.lock", "go.sum"])
    severity: warn
  - id: fail-closed-errors
    rule: not exists(code: "except.*pass")     # bare swallow of failures
    severity: warn
```

## Enforcement
Hard failures (`no-plaintext-secrets`, `env-interpolation-only`) block
resolution; warnings surface in `acds validate` output and the Lock.
