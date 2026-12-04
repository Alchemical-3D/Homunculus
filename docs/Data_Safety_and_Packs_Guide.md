# Homunculus v2 — Data Safety, Git Hooks & Modular Skill Packs

---

## 1. Multi-Compartment Data & Portability Firewall

Homunculus v2 enforces fail-closed secret, PII, and portability scanning via `homunculus_audit`:

- **Data Boundary (`boundary_staged` / `boundary_worktree` / `boundary_paths`)**: Scans staged blobs, working trees, or push stdin across UTF-8/16/32 text and ZIP-based documents (`.xlsx`, `.docx`, `.3mf`) against `homunculus_safety.json` compartment policies (`private`, `public`, `cleanroom`).
- **Portability (`portability`)**: Verifies clean-room/public repositories contain zero hardcoded OS user paths (`/home/<user>`, `C:\Users\<user>`) and zero top-level third-party `pip` imports (optional dependencies such as `PIL` must remain lazy inside `try/except ImportError`).
- **Git Hook Templates (`templates/hooks/`)**:
  - `pre-commit.sh` — runs live `homunculus.safety.scan_staged` before every commit (`--no-verify` is strictly forbidden).
  - `pre-push.sh` — runs live push-stdin boundary, remote-lock, and author-identity verification.
  - `post-worktree-sync.sh` — non-blocking hook that refreshes `.cache/memory_fts.db` silently on checkout/merge/rebase.

---

## 2. Modular Skill Packs (`--packs`)

Install only the packs you need with `scripts/install.py` (`install.sh` / `install.ps1`):

```bash
bash ./install.sh --client antigravity --packs core,studio
bash ./install.sh --client antigravity --packs all
```

| Pack | Skills Included | Location in Source Repo |
| :--- | :--- | :--- |
| **`core`** *(always included)* | `project-memory`, `claim-verification`, `pre-commit-gate`, `engineering-sandbox`, `subagent-orchestrator`, `skill-architect` | `skills/core/` |
| **`studio`** | `doc-and-card-studio`, `visual-studio` | `skills/packs/studio/` |
| **`hardware`** | `hardware-cad-inspector` | `skills/packs/hardware/` |
| **`learning`** | `teach-me` | `skills/packs/learning/` |
| **`voice`** | `author-voice-cadence` | `skills/packs/voice/` |

### Authoring Pack Scripts
1. Register new pack skills in `PACK_SKILLS` (`homunculus/config.py`) and optional script entrypoints in `_PACK_SCRIPTS` (`homunculus/packs/__init__.py`).
2. Keep pack scripts pure Python `3.10+` stdlib (lazy optional imports only), importing shared helpers from `homunculus._compat_paths` or `homunculus.memory`.
3. Validate before committing:
   ```bash
   python3 -B -m unittest discover -s tests -p "test_*.py"
   python3 -B -m homunculus audit portability --repo .
   python3 -B -m homunculus audit boundary --repo . --worktree
   ```
