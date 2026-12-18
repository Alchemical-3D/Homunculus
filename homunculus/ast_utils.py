"""Layer-0 isolated AST inspection leaf (keeps `ast` off the zero-heavy-import hook fast path)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Any


def inspect_python_ast_and_map(
    file_path: Path,
    *,
    local_modules: set[str] | None = None,
    source_text: str | None = None,
) -> dict[str, Any]:
    """Minimal AST check for syntax errors and non-stdlib top-level imports."""
    text = source_text if source_text is not None else file_path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(text, filename=str(file_path))
    except SyntaxError as exc:
        return {
            "syntax_error": {"line": exc.lineno or 1, "msg": exc.msg or str(exc)},
            "non_stdlib_imports": [],
        }

    stdlib = set(getattr(sys, "stdlib_module_names", ())) | set(sys.builtin_module_names)
    local_set = set(local_modules or ()) | {"homunculus", "scripts", "tests"}
    non_stdlib: list[dict[str, Any]] = []

    optional_lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try):
            handles_imp = any(
                h.type is None
                or (isinstance(h.type, ast.Name) and h.type.id in ("ImportError", "ModuleNotFoundError", "Exception"))
                or (
                    isinstance(h.type, ast.Tuple)
                    and any(isinstance(e, ast.Name) and e.id in ("ImportError", "ModuleNotFoundError") for e in h.type.elts)
                )
                for h in node.handlers
            )
            if handles_imp:
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.Import, ast.ImportFrom)) and hasattr(sub, "lineno"):
                        optional_lines.add(sub.lineno)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if node.lineno in optional_lines:
                continue
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top not in stdlib and top not in local_set:
                    non_stdlib.append({"line": node.lineno, "stmt": f"import {alias.name}"})
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0 or node.lineno in optional_lines:
                continue
            if node.module:
                top = node.module.split(".")[0]
                if top not in stdlib and top not in local_set:
                    non_stdlib.append({"line": node.lineno, "stmt": f"from {node.module} import ..."})

    return {"syntax_error": None, "non_stdlib_imports": non_stdlib}
