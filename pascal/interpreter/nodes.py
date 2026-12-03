from .token import Token


class Node:
    pass


class Number(Node):
    def __init__(self, token: Token):
        self.token: Token = token

    def __str__(self) -> str:
        return f"Number ({self.token})"


class Float(Number):
    def __init__(self, token: Token):
        super().__init__(token)

    def __str__(self) -> str:
        return f"Float ({self.token})"


class Int(Number):
    def __init__(self, token: Token):
        super().__init__(token)

    def __str__(self) -> str:
        return f"Int ({self.token})"


class BinOp(Node):
    def __init__(self, left: Node, op: Token, right: Node):
        self.left: Node = left
        self.op: Token = op
        self.right: Node = right

    def __str__(self) -> str:
        return f"BinOp{self.op.value} ({self.left}, {self.right})"


class UnaryOp(Node):
    def __init__(self, op: Token, operand: Node):
        self.op = op
        self.operand = operand

    def __str__(self) -> str:
        return f"UnaryOp{self.op.value} ({self.operand})"


class Variable(Node):
    def __init__(self, token: Token):
        self.token: Token = token
        self.name = self.token.value

    def __str__(self) -> str:
        return f"Variable ({self.name})"


class Assign(Node):
    def __init__(self, left: Variable, token: Token, right: Node):
        self.left = left
        self.token = token
        self.right = right

    def __str__(self) -> str:
        return f"Assign (`{self.left}`, `{self.right}`)"


class Compound(Node):
    def __init__(self):
        self.children: list[Node] = []


class NoOp(Node):
    pass
