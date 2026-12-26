# Domain Overlay — Coding

## Targeted Alignment Questions (Use Only What Is Missing)
1. Target language/runtime, entry files, and any locked interfaces/schemas that must not break?
2. What are the 2-3 nastiest edge cases or error states this must survive?
3. What exact test, build, or type-check command defines "green"?

## Domain Guardrails & Precision Levers
- Define explicit **input preconditions, guaranteed outputs/postconditions, and non-regression invariants**.
- Express complex multi-branch logic as compact **typed pseudocode** (`if/elif/else`, explicit return contracts) inside the prompt rather than ambiguous prose.
- Enforce minimal-diff discipline: modify only files required by the spec; avoid speculative refactors outside scope.

## Verification & Regression Oracle
- Unit + integration tests, static typing/linting, edge-case fixtures, and full regression re-run after every patch.

## Traps Blocked
- Silent edge-case drops, swallowed exceptions, test-gaming/hardcoding, "fix A / break B" regressions.
