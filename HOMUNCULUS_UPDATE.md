# 🔄 HOMUNCULUS — UPDATE & ROLLBACK GUIDE (`r2.1.1`)

**Safe, Read-Only-First Upgrade Workflow for Installed Homunculus Runtimes**

> [!IMPORTANT]
> **Hard Boundaries:**
>
> 1. **Never edit installed runtime files directly** (CoreGuard locks them `0444`). Always update via `scripts/install.py`.
> 2. **Never touch `<memory_root>/` permissions or unrelated plugins/secrets** (`.env*`, SSH keys, OAuth files).
> 3. **Never push to remotes** during an upgrade.

---

## Step 1 — Read-Only Inspection (`0` Disk Mutations)

Inspect your current installation state and record the rollback commit SHA before making any changes:

```bash
cd ~/Homunculus
git rev-parse HEAD
python3 -B scripts/install.py --inspect
```

Verify `installed_packs`, `installed_memory_root`, `installed_read_only`, and `in_sync` from the output.

---

## Step 2 — Fetch Target Release Tag

Pull the official release tag (for example `r2.1.1`) and check [`CHANGELOG.md`](CHANGELOG.md) for any upgrade impact notes:

```bash
git fetch --tags origin
git checkout r2.1.1
```

---

## Step 3 — Dry-Run Preview & Atomic Upgrade

Always preview with `--dry-run` first, then run `--upgrade` (for `pi`, `antigravity`, `cursor`, or `generic`) or `--sync-installed` to refresh all detected installs while preserving each client's packs and bound `memory_root` (a `[WARN]` is printed if any client has the `memory` pack enabled without a bound `memory_root`):

```bash
# Preview (0 disk mutations)
python3 -B scripts/install.py \
  --client pi \
  --packs core,memory,studio,hardware \
  --memory-root ~/Engineering/memory-v2 \
  --upgrade --dry-run

# Apply upgrade (re-locks runtime 0444; leaves memory vault untouched)
python3 -B scripts/install.py \
  --client pi \
  --packs core,memory,studio,hardware \
  --memory-root ~/Engineering/memory-v2 \
  --upgrade
```

If you updated pre-push hooks in your repos, ensure `templates/hooks/pre-push.sh` invokes `python3 -B -m homunculus.safety --repo "$REPO_ROOT" --push-stdin`.

---

## Step 4 — Offline Verification Gate

Confirm the upgraded install is in sync and healthy (set `PYTHONPATH` to your installed target dir from Step 1, e.g. `~/.pi/agent/homunculus` or `~/.gemini/config/plugins/homunculus`, so Python checks the installed runtime rather than the source checkout):

```bash
python3 -B scripts/install.py --inspect
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus status
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory status --memory-root ~/Engineering/memory-v2
```

Confirm `--inspect` reports `installed_read_only=True`, `installed_memory_root`, and `in_sync=True`. If your memory index schema changed, rebuild the disposable local cache:

```bash
PYTHONPATH=~/.pi/agent/homunculus python3 -B -m homunculus memory rebuild-index --memory-root ~/Engineering/memory-v2
```

---

## Emergency Rollback

If an upgrade fails verification, check out the rollback commit recorded in Step 1 and re-sync:

```bash
cd ~/Homunculus
git checkout <previous_sha_or_tag>
python3 -B scripts/install.py --sync-installed
python3 -B scripts/install.py --inspect
```

Your `<memory_root>/` Markdown vault is never modified or deleted by `--upgrade`, `--sync-installed`, or `--uninstall`.
