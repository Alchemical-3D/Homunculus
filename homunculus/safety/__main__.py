"""Public CLI entrypoint for `python3 -B -m homunculus.safety`."""

from __future__ import annotations

from homunculus.safety.git_adapter import main

if __name__ == "__main__":
    raise SystemExit(main())
