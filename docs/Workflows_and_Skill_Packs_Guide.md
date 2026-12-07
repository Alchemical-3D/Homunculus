<div align="center">

# 🧩 Workflows, Modular Skill Packs & Data Safety Guide

**How Homunculus's 8 Core Workflows, 4 Optional Drop-In Packs & Compartment Firewalls Impact Your Day-to-Day Engineering**

[**🏠 Main Landing Page**](../README.md) &nbsp;•&nbsp; [**🚀 Quick-Start Guide**](Quick_Start_and_Setup_Guide.md) &nbsp;•&nbsp; [**🧠 Memory & Obsidian**](Memory_and_Obsidian_Guide.md) &nbsp;•&nbsp; [**❓ FAQ**](FAQ.md) &nbsp;•&nbsp; [**🏗️ Technical Specs**](../ARCHITECTURE.md)

</div>

---

## 1. Visual Map: Core Workflows & Drop-In Packs

Homunculus keeps your AI editor lean by shipping **8 essential Core workflows** by default (`--packs core`) and packaging domain-specific tools into **4 optional drop-in packs** (`studio`, `hardware`, `learning`, `voice`) that you snap in only when you need them.

<p align="center">
  <img src="images/diagram_workflows_and_packs.svg" alt="Day-to-Day Engineering Workflows & Modular Skill Packs" width="100%" />
</p>

---

## 2. The 8 Core Workflows (`--packs core` — Always Included)

Here is what each Core workflow actually does in a normal engineering day:

| Core Skill | When It Fires | How It Helps Day to Day |
| :--- | :--- | :--- |
| **`project-memory`** | Mid-session recall (`recall`), before key edits (`preflight`), and lesson curation (`add` / `set_status` / `audit`). | Warns about file-specific traps before edits, records durable lessons, promotes cleanroom principles, and archives stale notes out of recall. |
| **`session-handoff`** | Turn-1 Two-Phase resume/fork + Restart Q&A (`kickstart` / `list_handoffs`) and manual user-requested session wrap-up (`handoff`). | Compiles verified (`homunculus_verify`), deep-linked dated handoffs under `<memory_root>/Handoffs/<Project>/`, tracks interim Git and embedded-memory drift on stale projects, and prompts a targeted Restart Q&A to resolve conflicts and direction before editing. |
| **`claim-verification`** | Whenever drafting or updating technical READMEs, BOMs, specs, or reports. | Runs `homunculus_verify` against real workspace sources (`27` qualifier groups, `[CALC]` math, `#L` code citations, 24-byte PNG dimensions) and issues a `VRF-<12hex>` receipt—stopping silent guesses and forcing `[TBD: ...]` markers instead. |
| **`pre-commit-gate`** | At milestone wrap-up, before `git commit` or `git push`. | Batches memory sync, claim receipts, live secret/compartment boundary scanning (`homunculus_audit`), and zero-PII portability checks into one clean release gate. |
| **`engineering-sandbox`** | Whenever testing risky scripts, parsers, validators, or repo migrations. | Runs commands inside a Copy-on-Write sandbox ([Bubblewrap (`bwrap`)](https://github.com/containers/bubblewrap) hardened namespaces on Linux -> APFS clones on macOS -> isolated copy + host SHA-256 check on Windows) so live host files cannot be accidentally mutated. |
| **`subagent-orchestrator`** | Multi-file exploration, broad audits, or parallel research angles. | Splits wide read-only research across parallel scoped subagents and anchors every finding on exact file/line citations, keeping your main conversation crisp and uncluttered. |
| **`skill-architect`** | Creating or auditing your own custom AI skills. | Checks new skills for trigger collisions, bloated rules, and duplicated guardrails so your agent setup stays sharp over time. |
| **`problem-solve`** | Invoked via `/problem-solve` on complex issues bound between a broken product and foundation risk. | Runs a 6-phase, 3-gate empirical loop: foundation seed, deep root analysis, multi-angle parallel CoW sandboxing (`0` host mutations), empirical cross-cut synthesis, second-round hardening re-test, and opt-in memory harvest. |

---

## 3. The 4 Optional Drop-In Packs (`--packs`)

Install any combination with `scripts/install.py` (`install.sh` / `install.ps1`)—and future upgrades via `--sync-installed` automatically remember and preserve your chosen packs:

```bash
# Example: Core + Documentation Studio + Hardware CAD Inspector
bash install.sh --client antigravity --packs core,studio,hardware

# Example: Full suite
bash install.sh --client antigravity --packs all
```

### Pack 1 — `studio` (`doc-and-card-studio` + `visual-studio`)
- **Best for**: Engineers maintaining public GitHub repositories, assembly guides, BOMs, or technical architecture docs.
- **Day-to-day impact**: Audits every relative Markdown/HTML link and GitHub alert (`audit_repo_docs.py`), formats screenshots and CAD renders into clean `#FFFFFF` rounded-corner drop-shadow cards (`format_image.py`, lazy optional [Pillow](https://python-pillow.org) with pure-stdlib PNG inspection fallback), and renders collision-checked engineering SVGs (`render_diagram.py`).

### Pack 2 — `hardware` (`hardware-cad-inspector`)
- **Best for**: 3D printer designers, mechanical engineers, and [Klipper](https://www.klipper3d.org)/firmware builders.
- **Day-to-day impact**: Measures exact STEP and STL outer bounding boxes (`X × Y × Z mm`), computes closed-mesh volumes (`cm³`), checks STEP<->STL mesh parity, and extracts [Klipper](https://www.klipper3d.org) `.cfg` pinout tables in pure Python stdlib—stopping an AI from guessing part dimensions or inventing COTS fasteners (`[CAD STOP GATE]`).

### Pack 3 — `learning` (`teach-me`)
- **Best for**: Learning a new protocol, circuit topology, or software architecture mid-project without derailing your work chat.
- **Day-to-day impact**: Runs `/teach-me` inside a throw-away subagent, writes a verified `Brief+` note to `<study_briefs_root>/` (outside active `<memory_root>/` so study notes never pollute project recall), and hands back a clean solid-line datasheet card.

### Pack 4 — `voice` (`author-voice-cadence`)
- **Best for**: Creators, technical writers, and open-source maintainers who hate generic robotic AI prose.
- **Day-to-day impact**: Analyzes your own historical devlogs, blogs, or Discord posts (`extract_voice_cadence.py`) to capture sentence length swing, clause-linking rhythm, contraction habits, and anti-AI lexicon across 4 registers (Blog, R&D Deep Dive, Concise Manuals, Reference Guides), then learns continuously from your edits via `/voice-learn`.

---

## 4. Data Safety: Multi-Compartment Firewall, Portability & Git Hooks

Homunculus enforces fail-closed privacy and cleanliness boundaries through **`homunculus_audit`**—catching mistakes *before* they ever leave your workstation.

### Multi-Compartment Boundary Firewall (`boundary_staged` / `boundary_worktree` / `boundary_paths`)
Define your workspace rules once in `homunculus_safety.json` (template at [`templates/homunculus_safety.example.json`](../templates/homunculus_safety.example.json)), marking each repository as **`private`**, **`public`**, or **`cleanroom`**:
- Scans staged Git blobs, working trees, or `pre-push` stdin across **UTF-8, UTF-16, and UTF-32** text files **and** ZIP-packaged documents (`.xlsx`, `.docx`, `.3mf` XML payloads).
- Flags raw secrets, OAuth JSONs, private keys, hidden Unicode BiDi/Tag spoofing characters, and private entity keywords trying to cross into a `public` or `cleanroom` repository.

### Zero-PII & Zero-Pip Portability Scanner (`portability`)
- Uses Python's built-in `ast` parser to confirm clean-room/public repos contain **zero hardcoded OS user paths** (personal home directory prefixes on Linux, macOS, or Windows) and **zero top-level third-party `pip` imports** (optional dependencies like `PIL` must stay lazy inside `try/except ImportError`).

### Ready-to-Use Git Hook Templates (`templates/hooks/`)
Wire these directly into `.git/hooks/` for automatic protection on every commit and push:
- **`pre-commit.sh`**: Runs live `homunculus.safety.scan_staged` before every commit (`--no-verify` is strictly forbidden in Homunculus rules).
- **`pre-push.sh`**: Runs live push-stdin boundary, remote-lock, and author-identity verification before anything reaches GitHub.
- **`post-worktree-sync.sh`**: Non-blocking hook that refreshes `.cache/memory_fts.db` quietly after checkout, merge, or rebase.

---

## 5. Authoring Your Own Skill Pack Script

Want to extend Homunculus with a custom pack? Follow the cleanroom pattern:
1. Place your skill under `skills/packs/<pack>/<skill>/SKILL.md` (with optional `scripts/`).
2. Register the skill in `PACK_SKILLS` inside `homunculus/config.py` and any script entrypoint in `_PACK_SCRIPTS` inside `homunculus/packs/__init__.py`.
3. Keep shipped scripts pure Python `3.10+` stdlib (lazy optional imports only) and validate before committing:
   ```bash
   python3 -B -m unittest discover -s tests -p "test_*.py"
   python3 -B -m homunculus audit portability --repo .
   python3 -B -m homunculus audit boundary --repo . --worktree
   ```

***

> ☕ **Support Open-Source Development on Ko-fi**
>
> Homunculus is free and open-source with zero cost to entry. If these workflows have saved you time or caught a leak before push, consider [leaving a tip on Ko-fi](https://ko-fi.com/alchemical3d)!
>
> [![Ko-Fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/alchemical3d)

***
*Documentation prepared with AI editorial assistance • Engineered & maintained by [Alchemical-3D](https://github.com/Alchemical-3D).*
