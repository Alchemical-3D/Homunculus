# Homunculus Deterministic CLI Oracles — Quick Reference Cheatsheet

> **Two-Mode `.py` Rule**:
> - **Routine Invocation**: Consult this cheatsheet (or `<script>.py --help`) first to save context tokens. Never inspect validator regexes to game or bypass a truth check.
> - **Porting, Extending, Auditing, or Debugging**: Reading the `.py` source code directly is **mandatory (`Chesterton's Fence`)**.

---

## 1. Portability & Data-Boundary Oracles (`<HOMUNCULUS_ROOT>/scripts/`)

```bash
# Audit repository for hardcoded paths, non-stdlib pip imports, and clean-room leaks
python3 <HOMUNCULUS_ROOT>/scripts/audit_portability.py --root .

# Audit staged git diff or full working tree against compartment / customer boundaries
python3 <HOMUNCULUS_ROOT>/scripts/audit_data_boundary.py --repo . --compartment cleanroom --worktree
```

## 2. Dual-Mode Project Memory Oracle (`<HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py`)

```bash
# Initialize Headless or Obsidian memory root
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root ./memory --init-memory --mode headless

# Scaffold a new project dossier with entity tag
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py \
  --memory-root ./memory \
  --init-project <Project> \
  --repo-path /path/to/repo \
  --entity <EntityName>

# Separate Hardware vs. Software Telemetry Sync + Audit
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root ./memory --project <Project> --sync-hardware
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root ./memory --project <Project> --sync-software
python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root ./memory --audit
```

## 3. Hardware CAD & Firmware Telemetry Oracle (`<HOMUNCULUS_ROOT>/skills/subagent-orchestrator/scripts/inspect_hardware_ecosystem.py`)

```bash
# Extract STEP/STL bounding boxes, cylindrical hole counts, and .cfg pins/kinematics
python3 <HOMUNCULUS_ROOT>/skills/subagent-orchestrator/scripts/inspect_hardware_ecosystem.py \
  --repo /path/to/repo \
  --memory-root ./memory \
  --project <Project>
```

## 4. Claim Verification Oracle (`<HOMUNCULUS_ROOT>/skills/claim-verification/scripts/verify_claims.py`)

```bash
# Verify quantitative claims, part IDs, line anchors, and Quarantine isolation
python3 <HOMUNCULUS_ROOT>/skills/claim-verification/scripts/verify_claims.py \
  --target <deliverable.md> \
  --sources <src1> <src2> \
  --project-dir ./memory/Projects/<Project> \
  --strict-provenance
```

## 5. Skill Hygiene & Token Footprint Oracle (`<HOMUNCULUS_ROOT>/skills/skill-architect/scripts/audit_skill_hygiene.py`)

```bash
# Run advisory redundancy, trigger overlap, and structure audit
python3 <HOMUNCULUS_ROOT>/skills/skill-architect/scripts/audit_skill_hygiene.py --root . --audit --strict-structure
```

## 6. Cross-OS CoW Sandbox Runner (`<HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py`)

```bash
# Run isolated OS Dry-Run with positive controls and adversarial +faults injection
python3 <HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py \
  --mode dry-run \
  --target-dir . \
  --spec /path/to/sandbox_spec.json \
  --faults
```

## 7. Publication SVG & Showcase Card Oracles (`<HOMUNCULUS_ROOT>/skills/visual-studio/` & `<HOMUNCULUS_ROOT>/skills/doc-and-card-studio/`)

```bash
# Render zero-collision SVG diagram from JSON spec
python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/render_diagram.py --spec diagram_spec.json --output diagram.svg

# Format PNG showcase card (#FFFFFF interior, 12px radius, Gaussian drop shadow)
python3 <HOMUNCULUS_ROOT>/skills/doc-and-card-studio/scripts/format_image.py input.png -o output_card.png

# Audit repository Markdown docs, alert blocks, relative links, and image cards
python3 <HOMUNCULUS_ROOT>/skills/doc-and-card-studio/scripts/audit_repo_docs.py /path/to/repo
```
