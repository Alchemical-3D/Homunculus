#!/usr/bin/env python3
"""Self-bootstrapping CLI wrapper for Homunculus Memory Pack admin commands.

Allows agents and users inside any supported harness (Pi, Antigravity, Cursor, Generic)
to run `init`, `init-project`, `status`, `audit`, `rebuild-index`, `extract`, and `staged`
without manual PYTHONPATH setup while honoring the installed runtime's bound `memory_root`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def _locate_runtime_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "homunculus" / "__init__.py").is_file():
            return parent
    raise RuntimeError(f"Unable to locate homunculus package root from {here}")


def main(argv: list[str] | None = None) -> int:
    runtime_root = _locate_runtime_root()
    root_str = str(runtime_root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    if (runtime_root / ".homunculus-manifest.json").is_file():
        os.environ.setdefault("HOMUNCULUS_INSTALLED_ROOT", root_str)

    from homunculus.__main__ import main as cli_main

    args = list(sys.argv[1:] if argv is None else argv)
    return cli_main(["memory", *args])


if __name__ == "__main__":
    raise SystemExit(main())
