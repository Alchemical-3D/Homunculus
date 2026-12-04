# Homunculus v2 — AI-Guided Upgrade & Migration Runbook (`HOMUNCULUS_UPDATE`)

> **Safe Upgrades:** Homunculus's `PreToolUse` CoreGuard blocks ad-hoc edits to the installed runtime copy, while explicitly allowing single, unchained invocations of `scripts/install.py` (`install.sh` / `install.ps1`).
> **Memory Safety:** Your `<memory_root>/` Markdown vault is never deleted or locked read-only during upgrades.

---

## Path A — Standard v2 -> v2 Upgrade

1. **Pull Latest Source:**
   ```bash
   git pull --ff-only
   ```
2. **Run Diff-Aware Upgrade:**
   Re-run the installer with your client and desired packs. If the installed runtime is already identical, `install.py` exits cleanly with zero directory inode swap.
   ```bash
   bash ./install.sh --upgrade --client antigravity --packs core,studio
   ```
3. **Verify Status:**
   ```bash
   python3 -B -m homunculus status
   ```

---

## Path B — Upgrading From Homunculus v0.3.x (`Ring 0` / `governance_seal.json`) to v2

> **Engine vs. Data Change:** In v2, **100% of `<memory_root>/` lives outside any read-only seal**. Legacy `0444` locks on memory archives/standards and `Directory/governance_seal.json` are removed cleanly in favor of writable Git-backed Markdown + a disposable `.cache/memory_fts.db` FTS5 cache.

1. **Back Up Your Memory Vault First (Git Commit Recommended):**
   ```bash
   git -C /path/to/memory status --short
   ```
2. **Run Non-Destructive Dry-Run Migration (Modifies `0` Files):**
   ```bash
   python3 -B -m homunculus memory --memory-root /path/to/memory migrate --dry-run
   ```
   Review the summary with the user (projects indexed, `0444` files to unlock, legacy seal files to archive into `.cache/legacy_v038_backup_*`).
3. **Run Live Migration (After User Confirmation):**
   ```bash
   python3 -B -m homunculus memory --memory-root /path/to/memory migrate
   ```
4. **Install v2 Plugin & Clean Legacy v0.3.x Symlinks:**
   ```bash
   bash ./install.sh --client antigravity --packs all --clean-legacy-symlinks
   ```
   `--clean-legacy-symlinks` removes **only** legacy `~/.gemini/config/{rules,skills}` symlinks pointing into `Homunculus`, leaving all unrelated user skills and sibling plugins completely untouched.
5. **Verify Vault Hygiene & Runtime Status:**
   ```bash
   python3 -B -m homunculus memory --memory-root /path/to/memory audit
   python3 -B -m homunculus status
   ```
