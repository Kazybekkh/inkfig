"""Safe arithmetic expressions.

User text is never passed to ``eval`` or ``exec``. It is parsed with
:mod:`ast` and the tree is walked by hand, allowing only a small whitelist of
node types, names and functions. Evaluation uses numpy, so variables may be
arrays.

Each expression has a fixed set of variables: ``x`` for graphs ``y = f(x)``,
``t`` for parametric and polar curves, ``x, y`` for surfaces ``z = f(x, y)``,
``u, v`` for parametric surfaces, and none for plain numbers such as ``2*pi``.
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
    """A validated expression. Call it with one value (or array) per variable."""

    def __init__(self, text: str, variables: tuple[str, ...] = ("x",)):
        self.text = text.strip()
        self.variables = tuple(variables)
        if not self.text:
            raise ExprError("empty expression")
        source = self.text.replace("^", "**")
        try:
            tree = ast.parse(source, mode="eval")
        except SyntaxError as exc:
            raise ExprError(f"cannot parse expression {self.text!r}") from exc
        _check(tree, self.variables)
        self._tree = tree

    def __call__(self, *args):
        if len(args) != len(self.variables):
            raise TypeError(f"{self!r} takes {len(self.variables)} argument(s)")
        arrays = [np.asarray(a, dtype=float) for a in args]
        env = dict(zip(self.variables, arrays))
        try:
            with np.errstate(all="ignore"):
                value = _eval(self._tree.body, env)
        except (OverflowError, ZeroDivisionError) as exc:
            raise ExprError(f"cannot evaluate {self.text!r}: {exc}") from exc
        shape = np.broadcast_shapes(*(a.shape for a in arrays)) if arrays else ()
        if np.shape(value) != shape:
            value = np.broadcast_to(value, shape).astype(float)
        return value

    def __repr__(self) -> str:
        return f"Expr({self.text!r})"


def _allowed_names(variables: tuple[str, ...]) -> str:
    return ", ".join([*variables, *CONSTANTS])


def _check(node: ast.AST, variables: tuple[str, ...]) -> None:
    """Reject any node that is not on the whitelist, recursively."""
    if isinstance(node, ast.Expression):
        _check(node.body, variables)
    elif isinstance(node, ast.BinOp):
        if type(node.op) not in BINOPS:
            raise ExprError(f"operator {type(node.op).__name__} is not allowed")
        _check(node.left, variables)
        _check(node.right, variables)
    elif isinstance(node, ast.UnaryOp):
        if type(node.op) not in UNARYOPS:
            raise ExprError(f"operator {type(node.op).__name__} is not allowed")
        _check(node.operand, variables)
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ExprError(f"constant {node.value!r} is not a number")
    elif isinstance(node, ast.Name):
        if node.id not in variables and node.id not in CONSTANTS:
            raise ExprError(f"unknown name {node.id!r} (allowed: {_allowed_names(variables)})")
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
            raise ExprError("only these functions may be called: " + ", ".join(FUNCTIONS))
        if node.keywords or any(isinstance(a, ast.Starred) for a in node.args):
            raise ExprError(f"{node.func.id}() takes plain positional arguments only")
        if len(node.args) != 1:
            raise ExprError(f"{node.func.id}() takes exactly one argument")
        _check(node.args[0], variables)
    else:
        raise ExprError(f"{type(node).__name__} is not allowed in an expression")


def _eval(node: ast.AST, env: dict):
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return env[node.id] if node.id in env else CONSTANTS[node.id]
    if isinstance(node, ast.BinOp):
        return BINOPS[type(node.op)](_eval(node.left, env), _eval(node.right, env))
    if isinstance(node, ast.UnaryOp):
        return UNARYOPS[type(node.op)](_eval(node.operand, env))
    if isinstance(node, ast.Call):
        return FUNCTIONS[node.func.id](_eval(node.args[0], env))
    raise ExprError(f"{type(node).__name__} is not allowed in an expression")


def number(text: str) -> float:
    """Evaluate a constant expression such as ``2*pi`` or ``-pi/2``."""
    try:
        expr = Expr(text, variables=())
    except ExprError as exc:
        raise ExprError(f"{text.strip()!r} must be a number: {exc}") from exc
    value = float(expr())
    if not np.isfinite(value):
        raise ExprError(f"{text.strip()!r} is not a finite number")
    return value
