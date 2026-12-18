"""Deterministic AST dimensional math evaluator for `[CALC: ...]` verification markers."""

from __future__ import annotations

import ast
import re
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from homunculus.claims.constants import (
    SINGLE_NUM_UNIT_RE,
    UNIT_ALIASES,
    UNIT_DIMENSIONS,
    canonicalize_unit,
    parse_num,
)

if TYPE_CHECKING:
    from homunculus.claims.index import SourceIndex


DimVec = Tuple[int, int, int, int, int, int, int]

ZERO_DIM_VEC: DimVec = (0, 0, 0, 0, 0, 0, 0)

_DIM_AXIS_SYMBOLS: Tuple[str, ...] = ("L", "M", "T", "I", "Theta", "B", "Angle")

DIM_NAME_TO_VEC: Dict[str, DimVec] = {
    "length": (1, 0, 0, 0, 0, 0, 0),
    "area": (2, 0, 0, 0, 0, 0, 0),
    "volume": (3, 0, 0, 0, 0, 0, 0),
    "mass": (0, 1, 0, 0, 0, 0, 0),
    "time": (0, 0, 1, 0, 0, 0, 0),
    "current": (0, 0, 0, 1, 0, 0, 0),
    "temperature": (0, 0, 0, 0, 1, 0, 0),
    "data": (0, 0, 0, 0, 0, 1, 0),
    "angle": (0, 0, 0, 0, 0, 0, 1),
    "speed": (1, 0, -1, 0, 0, 0, 0),
    "flow": (3, 0, -1, 0, 0, 0, 0),
    "frequency": (0, 0, -1, 0, 0, 0, 0),
    "force": (1, 1, -2, 0, 0, 0, 0),
    "pressure": (-1, 1, -2, 0, 0, 0, 0),
    "energy": (2, 1, -2, 0, 0, 0, 0),
    "torque": (2, 1, -2, 0, 0, 0, 0),
    "power": (2, 1, -3, 0, 0, 0, 0),
    "voltage": (2, 1, -3, -1, 0, 0, 0),
    "resistance": (2, 1, -3, -2, 0, 0, 0),
    "capacitance": (-2, -1, 4, 2, 0, 0, 0),
    "inductance": (2, 1, -2, -2, 0, 0, 0),
    "charge": (0, 0, 1, 1, 0, 0, 0),
    "data_rate": (0, 0, -1, 0, 0, 1, 0),
    "joule_thomson": (1, -1, 2, 0, 1, 0, 0),
}

VEC_TO_PRIMARY_DIM_NAME: Dict[DimVec, str] = {
    vec: name for name, vec in DIM_NAME_TO_VEC.items() if name != "torque"
}

def _dim_name_to_vec(dim_name: Optional[str]) -> DimVec:
    if not dim_name or dim_name in ("count", "ratio"):
        return ZERO_DIM_VEC
    if dim_name in DIM_NAME_TO_VEC:
        return DIM_NAME_TO_VEC[dim_name]
    raise ValueError(f"Unsupported physical dimension in arithmetic: {dim_name}")

def _format_dim_vec(vec: DimVec, hint_name: Optional[str] = None) -> Optional[str]:
    if vec == ZERO_DIM_VEC:
        return None
    if hint_name and DIM_NAME_TO_VEC.get(hint_name) == vec:
        return hint_name
    if vec in VEC_TO_PRIMARY_DIM_NAME:
        return VEC_TO_PRIMARY_DIM_NAME[vec]
    parts = [
        f"{sym}^{exp}" if exp != 1 else sym
        for sym, exp in zip(_DIM_AXIS_SYMBOLS, vec)
        if exp != 0
    ]
    return "*".join(parts)

def _safe_eval_arith_with_dim(
    node: ast.AST, unit_vars: Dict[str, Tuple[float, Optional[str]]]
) -> Tuple[float, DimVec, Optional[str]]:
    """Safely evaluate arithmetic (+, -, *, /, **) with 7-axis physical exponent vector propagation (R0-TM-06)."""
    if isinstance(node, ast.Expression):
        return _safe_eval_arith_with_dim(node.body, unit_vars)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value), ZERO_DIM_VEC, None
    if isinstance(node, ast.Name):
        if node.id in unit_vars:
            val, d_name = unit_vars[node.id]
            norm_name = None if d_name in (None, "count", "ratio") else d_name
            return val, _dim_name_to_vec(norm_name), norm_name
        raise ValueError(f"Unknown variable: {node.id}")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v, vec, lbl = _safe_eval_arith_with_dim(node.operand, unit_vars)
        return (v if isinstance(node.op, ast.UAdd) else -v), vec, lbl
    if isinstance(node, ast.BinOp):
        v1, vec1, lbl1 = _safe_eval_arith_with_dim(node.left, unit_vars)
        v2, vec2, lbl2 = _safe_eval_arith_with_dim(node.right, unit_vars)
        if isinstance(node.op, (ast.Add, ast.Sub)):
            if vec1 != ZERO_DIM_VEC and vec2 != ZERO_DIM_VEC:
                if vec1 != vec2 or (
                    lbl1 in ("energy", "torque") and lbl2 in ("energy", "torque") and lbl1 != lbl2
                ):
                    raise ValueError(
                        f"Incompatible dimensions in {'addition' if isinstance(node.op, ast.Add) else 'subtraction'}: "
                        f"{_format_dim_vec(vec1, lbl1)} vs {_format_dim_vec(vec2, lbl2)}"
                    )
            out_vec = vec1 if vec1 != ZERO_DIM_VEC else vec2
            out_lbl = lbl1 or lbl2
            return (v1 + v2 if isinstance(node.op, ast.Add) else v1 - v2), out_vec, out_lbl
        if isinstance(node.op, ast.Mult):
            res_vec: DimVec = tuple(a + b for a, b in zip(vec1, vec2))  # type: ignore[assignment]
            return v1 * v2, res_vec, _format_dim_vec(res_vec)
        if isinstance(node.op, ast.Div):
            res_vec = tuple(a - b for a, b in zip(vec1, vec2))  # type: ignore[assignment]
            return v1 / v2, res_vec, _format_dim_vec(res_vec)
        if isinstance(node.op, ast.Pow):
            if vec2 != ZERO_DIM_VEC:
                raise ValueError("Exponents must be dimensionless scalars")
            scaled: List[int] = []
            for comp in vec1:
                prod = comp * v2
                if abs(prod - round(prod)) > 1e-6:
                    raise ValueError(f"Non-integer physical dimension exponent ({comp} * {v2})")
                scaled.append(int(round(prod)))
            pow_vec: DimVec = tuple(scaled)  # type: ignore[assignment]
            return v1 ** v2, pow_vec, _format_dim_vec(pow_vec)
    raise ValueError(f"Unsupported arithmetic node: {type(node).__name__}")

def verify_calc_marker(
    calc_body: str, idx: SourceIndex, require_source_operands: bool = True
) -> Tuple[bool, str, Optional[Tuple[float, str]], Optional[float]]:
    """
    Verify `[CALC: <lhs_expr> = <rhs_val><unit>]`:
      1. Every `<num><unit>` operand in `<lhs_expr>` must exist in `idx.num_units` (when require_source_operands=True).
      2. Every bare number in `<lhs_expr>` (excluding `** 2` / `** 3` formula exponents)
         must exist in `idx.numbers_all` (when require_source_operands=True).
      3. Pure arithmetic `<lhs_expr>` must equal `<rhs_val>` within rounding tolerance.
      4. Dimensional physics must hold: units must not suffer dimensional mismatch.
    Returns `(ok, tag, derived_num_unit_pair, derived_rhs_number)`.
    """
    if "=" not in calc_body:
        return False, "CALC_SYNTAX_ERROR", None, None
    lhs_raw, rhs_raw = calc_body.split("=", 1)

    unit_vars: Dict[str, Tuple[float, Optional[str]]] = {}
    lhs_expr = lhs_raw
    lhs_bare_scan = lhs_raw
    unit_matches = list(SINGLE_NUM_UNIT_RE.finditer(lhs_raw))

    for idx_i, m in enumerate(reversed(unit_matches)):
        n_str, sep, u_str = m.group(1), m.group(2), m.group(3)
        cu = canonicalize_unit(u_str, sep) or UNIT_ALIASES.get(re.sub(r"\s+", " ", u_str.lower().strip()))
        if not cu:
            continue
        val = parse_num(n_str)
        if require_source_operands:
            ok_op, _ = idx.has_num_unit(val, cu)
            if not ok_op:
                return False, f"CALC_UNBACKED_OPERAND({m.group(0).strip()})", None, None
        var_name = f"__u{idx_i}__"
        dim = UNIT_DIMENSIONS.get(cu)
        if dim == "count":
            dim = None
        unit_vars[var_name] = (val, dim)
        st, en = m.start(), m.end()
        lhs_expr = lhs_expr[:st] + var_name + lhs_expr[en:]

    for m in unit_matches:
        st, en = m.start(), m.end()
        lhs_bare_scan = lhs_bare_scan[:st] + (" " * (en - st)) + lhs_bare_scan[en:]

    lhs_bare_no_exp = re.sub(r"(?:\*\*|\^)\s*[234]\b", " ", lhs_bare_scan)
    if require_source_operands:
        for m_bare in re.finditer(r"(?<![A-Za-z0-9_.])[+-]?\d+(?:,\d{3})*(?:\.\d+)?(?![A-Za-z0-9_.])", lhs_bare_no_exp):
            bval = round(parse_num(m_bare.group(0)), 6)
            if bval not in idx.numbers_all:
                return False, f"CALC_UNBACKED_NUMBER({m_bare.group(0)})", None, None

    lhs_expr = re.sub(r"(?<=\d),(?=\d{3}\b)", "", lhs_expr)
    lhs_expr = lhs_expr.replace("×", "*").replace("^", "**")

    derived_pair: Optional[Tuple[float, str]] = None
    rhs_dim: Optional[str] = None
    m_rhs_unit = SINGLE_NUM_UNIT_RE.search(rhs_raw)
    if m_rhs_unit:
        rhs_val = parse_num(m_rhs_unit.group(1))
        rhs_cu = canonicalize_unit(m_rhs_unit.group(3), m_rhs_unit.group(2)) or UNIT_ALIASES.get(
            re.sub(r"\s+", " ", m_rhs_unit.group(3).lower().strip())
        )
        if rhs_cu:
            derived_pair = (round(rhs_val, 6), rhs_cu)
            rhs_dim = UNIT_DIMENSIONS.get(rhs_cu)
            if rhs_dim == "count":
                rhs_dim = None
    else:
        m_rhs = re.search(r"[+-]?\d+(?:,\d{3})*(?:\.\d+)?", rhs_raw)
        if not m_rhs:
            return False, "CALC_MISSING_RHS_VALUE", None, None
        rhs_val = parse_num(m_rhs.group(0))

    try:
        tree = ast.parse(lhs_expr.strip(), mode="eval")
        calc_val, calc_vec, calc_dim = _safe_eval_arith_with_dim(tree, unit_vars)
        rhs_vec = _dim_name_to_vec(rhs_dim)
    except Exception as exc:
        return False, f"CALC_EVAL_ERROR({exc})", None, None

    if rhs_dim is not None and calc_vec != ZERO_DIM_VEC and calc_vec != rhs_vec:
        return False, f"CALC_DIMENSIONAL_MISMATCH(lhs={_format_dim_vec(calc_vec, calc_dim)},rhs={rhs_dim})", None, None
    if rhs_dim is not None and calc_vec == ZERO_DIM_VEC and rhs_dim not in ("ratio", "count"):
        return False, f"CALC_DIMENSIONAL_MISMATCH(lhs=dimensionless,rhs={rhs_dim})", None, None
    if rhs_dim is None and calc_vec != ZERO_DIM_VEC:
        return False, f"CALC_DROPPED_UNIT(expected_dim={_format_dim_vec(calc_vec, calc_dim)})", None, None

    tol = max(0.015, abs(calc_val) * 0.005)
    if abs(calc_val - rhs_val) > tol:
        return False, f"CALC_MATH_MISMATCH(expected={calc_val:.4g},got={rhs_val})", None, None

    return True, "VERIFIED_CALC", derived_pair, round(rhs_val, 6)
