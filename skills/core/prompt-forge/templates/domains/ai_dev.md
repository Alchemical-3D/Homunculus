# Domain Overlay — AI Development

## Targeted Alignment Questions (Use Only What Is Missing)
1. Target model(s)/runtime (frontier reasoning, fast/cheap cloud, local SLM, multi-agent harness) and hard latency/cost/context limits?
2. Which parts of the workflow belong in **deterministic code/tools** vs. **LLM judgment**?
3. How will outputs be evaluated (strict schema, automated eval suite, rubric grader, paired blind-vs-visible test)?

## Domain Guardrails & Precision Levers
- **Deterministic-First Boundary:** Keep math, schema validation, file parsing, and state persistence in deterministic code/tools; reserve the LLM for synthesis, judgment, and planning.
- **Model-Class Tailoring:** Omit legacy prompting anti-patterns on reasoning models (manual CoT bloat, empty personas) and supply crisp structure/examples for smaller/local models.
- **Context & Tool Hygiene:** Define context-budget caps, tool-output compaction/clearing rules, and clean-milestone handoffs to prevent context rot.
- **Anti-Sycophancy & Factored Evaluation:** Separate generator prompts from evaluator rubrics; require binary pass/fail criteria with verbatim evidence citations instead of vague 1-10 vibes.
- **Paired Blind-vs-Visible Validation:** Test prompt/agent changes on both an uncoached realistic blind input and a targeted edge-case run across multiple trials.

## Verification & Regression Oracle
- Schema/contract validation, automated eval set / rubric pass rate, paired blind-vs-visible comparison, token/latency budget check.

## Traps Blocked
- Over-prompting reasoning models, context rot in multi-turn agents, LLM grading its own work leniently, brittle regexes over evolving model behavior, single-run overfitting.
