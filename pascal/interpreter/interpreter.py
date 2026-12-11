from .errors import PascalRuntimeError
from .nodes import (
    Assign,
    BinOp,
    Compound,
    Float,
    Int,
    Node,
    NoOp,
    UnaryOp,
    Variable,
)
from .parser import Parser


class NodeVisitor:
    def visit(self, node: Node):
        method_name = f"visit_{type(node).__name__.lower()}"
        visitor = getattr(self, method_name, None)
        if visitor is None:
            raise ValueError(f"no visitor for {type(node).__name__}")
        return visitor(node)


class Interpreter(NodeVisitor):
    def __init__(self):
        self.parser = Parser()
        self.scopes: list[dict[str, int | float]] = [{}]

    def visit_int(self, node: Int) -> int:
        return int(node.token.value)

    def visit_float(self, node: Float) -> float:
        return float(node.token.value)

    def visit_binop(self, node: BinOp) -> int | float:
        left = self.visit(node.left)
        right = self.visit(node.right)
        match node.op.value:
            case "+":
                return left + right
            case "-":
                return left - right
            case "*":
                return left * right
            case "/":
                if right == 0:
                    raise PascalRuntimeError(
                        "division by zero",
                        node.op.line,
                        node.op.column,
                    )
                return left / right
            case "^":
                try:
                    result = left**right
                except ZeroDivisionError:
                    raise PascalRuntimeError(
                        "division by zero",
                        node.op.line,
                        node.op.column,
                    ) from None
                except OverflowError:
                    raise PascalRuntimeError(
                        "numeric overflow",
                        node.op.line,
                        node.op.column,
                    ) from None
                if isinstance(result, complex):
                    raise PascalRuntimeError(
                        "invalid exponentiation result",
                        node.op.line,
                        node.op.column,
                    )
                return result
            case "mod":
                try:
                    result = left % right
                    return result
                except ZeroDivisionError:
                    raise PascalRuntimeError(
                        "division by zero",
                        node.op.line,
                        node.op.column,
                    ) from None
            case _:
                raise ValueError(f"invalid operator {node.op.value!r}")

    def visit_unaryop(self, node: UnaryOp) -> int | float:
        value = self.visit(node.operand)
        if node.op.value == "-":
            return -value
        if node.op.value == "+":
            return +value
        raise ValueError(f"invalid unary operator {node.op.value}")

    def _find_scope(self, name: str) -> dict[str, int | float] | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope
        return None

    def _execute_compound(self, node: Compound, *, new_scope: bool):
        if new_scope:
            self.scopes.append({})
        try:
            for child in node.children:
                self.visit(child)
        finally:
            if new_scope:
                self.scopes.pop()

    def eval(self, code: str) -> dict[str, int | float]:
        self.scopes = [{}]
        tree = self.parser.parse(code)
        self._execute_compound(tree, new_scope=False)
        print(tree)
        return self.scopes[0]

    def visit_compound(self, node: Compound):
        self._execute_compound(node, new_scope=True)

    def visit_assign(self, node: Assign):
        var_name = node.left.name
        value = self.visit(node.right)
        scope = self._find_scope(var_name)
        if scope is None:
            self.scopes[-1][var_name] = value
        else:
            scope[var_name] = value

    def visit_variable(self, node: Variable) -> int | float:
        var_name = node.name
        scope = self._find_scope(var_name)
        if scope is None:
            raise PascalRuntimeError(
                f"undefined variable {var_name!r}",
                node.token.line,
                node.token.column,
            )
        return scope[var_name]

    def visit_noop(self, node: NoOp):
        return None
