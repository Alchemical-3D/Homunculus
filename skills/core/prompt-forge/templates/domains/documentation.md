# Domain Overlay — Documentation

## Targeted Alignment Questions (Use Only What Is Missing)
1. Who is the target reader (skill level, goal) and what must they be able to accomplish after reading?
2. What source files, repos, BOMs, or measurements serve as ground truth?
3. Required structure, density, and style/tone register (e.g., concise reference runbook vs. step-by-step maker assembly guide)?

## Domain Guardrails & Precision Levers
- Separate **Style** (structural genre: quickstart, assembly guide, API ref, SOP) from **Tone** (voice register: direct engineering, approachable maker, formal spec) without injecting generic role personas.
- For long guides, draft and align on a **structural skeleton/outline first**, then expand sections cleanly without losing hierarchy.
- **Source-Backed Literal Accuracy:** Every command, flag, pin, part count, and file path must trace to verified project sources or carry an explicit named `[TBD: <item>]` placeholder.
- Place prerequisites/BOM upfront, use exact copyable commands, and put safety/failure warnings directly at the point of risk.

## Verification & Regression Oracle
- Fact-check pass against workspace source files (commands, paths, pinouts, counts), broken-link/schema check, "cold reader" completeness audit.

## Traps Blocked
- Generic filler prose, stale/hallucinated CLI flags or part counts, buried safety warnings, wall-of-text formatting.
