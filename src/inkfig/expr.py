"""Safe arithmetic expressions in one variable, ``x``.

User text is never passed to ``eval`` or ``exec``. It is parsed with
:mod:`ast` and the tree is walked by hand, allowing only a small whitelist of
node types, names and functions. Evaluation uses numpy, so ``x`` may be an
array.
"""

from __future__ import annotations

import ast
import operator

import numpy as np


class ExprError(ValueError):
    """An expression is malformed or uses something that is not allowed."""


FUNCTIONS = {
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "exp": np.exp,
    "log": np.log,
    "sqrt": np.sqrt,
    "abs": np.abs,
}

CONSTANTS = {"pi": np.pi, "e": np.e}

BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}

UNARYOPS = {ast.USub: operator.neg, ast.UAdd: operator.pos}


class Expr:
    """A validated expression. Call it with a number or numpy array."""

    def __init__(self, text: str):
        self.text = text.strip()
        if not self.text:
            raise ExprError("empty expression")
        source = self.text.replace("^", "**")
        try:
            tree = ast.parse(source, mode="eval")
        except SyntaxError as exc:
            raise ExprError(f"cannot parse expression {self.text!r}") from exc
        _check(tree)
        self._tree = tree
        self.uses_x = any(isinstance(n, ast.Name) and n.id == "x" for n in ast.walk(tree))

    def __call__(self, x):
        try:
            with np.errstate(all="ignore"):
                value = _eval(self._tree.body, np.asarray(x, dtype=float))
        except (OverflowError, ZeroDivisionError) as exc:
            raise ExprError(f"cannot evaluate {self.text!r}: {exc}") from exc
        if np.ndim(value) == 0 and np.ndim(x) > 0:
            value = np.full(np.shape(x), float(value))
        return value

    def __repr__(self) -> str:
        return f"Expr({self.text!r})"


def _check(node: ast.AST) -> None:
    """Reject any node that is not on the whitelist, recursively."""
    if isinstance(node, ast.Expression):
        _check(node.body)
    elif isinstance(node, ast.BinOp):
        if type(node.op) not in BINOPS:
            raise ExprError(f"operator {type(node.op).__name__} is not allowed")
        _check(node.left)
        _check(node.right)
    elif isinstance(node, ast.UnaryOp):
        if type(node.op) not in UNARYOPS:
            raise ExprError(f"operator {type(node.op).__name__} is not allowed")
        _check(node.operand)
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ExprError(f"constant {node.value!r} is not a number")
    elif isinstance(node, ast.Name):
        if node.id != "x" and node.id not in CONSTANTS:
            raise ExprError(f"unknown name {node.id!r} (allowed: x, pi, e)")
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
            raise ExprError("only these functions may be called: " + ", ".join(FUNCTIONS))
        if node.keywords or any(isinstance(a, ast.Starred) for a in node.args):
            raise ExprError(f"{node.func.id}() takes plain positional arguments only")
        if len(node.args) != 1:
            raise ExprError(f"{node.func.id}() takes exactly one argument")
        _check(node.args[0])
    else:
        raise ExprError(f"{type(node).__name__} is not allowed in an expression")


def _eval(node: ast.AST, x: np.ndarray):
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return x if node.id == "x" else CONSTANTS[node.id]
    if isinstance(node, ast.BinOp):
        return BINOPS[type(node.op)](_eval(node.left, x), _eval(node.right, x))
    if isinstance(node, ast.UnaryOp):
        return UNARYOPS[type(node.op)](_eval(node.operand, x))
    if isinstance(node, ast.Call):
        return FUNCTIONS[node.func.id](_eval(node.args[0], x))
    raise ExprError(f"{type(node).__name__} is not allowed in an expression")


def number(text: str) -> float:
    """Evaluate a constant expression such as ``2*pi`` or ``-pi/2``."""
    expr = Expr(text)
    if expr.uses_x:
        raise ExprError(f"{text.strip()!r} must be a number, not depend on x")
    value = float(expr(0.0))
    if not np.isfinite(value):
        raise ExprError(f"{text.strip()!r} is not a finite number")
    return value
