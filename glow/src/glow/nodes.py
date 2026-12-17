from .token import Token


class Node:
    pass


class Program(Node):
    def __init__(self, count: "Int", statements: list[Node]):
        self.count = count
        self.statements = statements

    def __str__(self) -> str:
        stmts = ", ".join(str(s) for s in self.statements)
        return f"Program(leds={self.count}, [{stmts}])"


class Int(Node):
    def __init__(self, token: Token):
        self.token = token
        self.value = int(token.value)

    def __str__(self) -> str:
        return f"Int({self.value})"


class All(Node):
    def __init__(self, token: Token):
        self.token = token

    def __str__(self) -> str:
        return "All"


class HexLiteral(Node):
    def __init__(self, token: Token):
        self.token = token
        self.value = token.value

    def __str__(self) -> str:
        return f"HexLiteral({self.value})"


class TimeLiteral(Node):
    def __init__(self, number_token: Token, unit_token: Token):
        self.token = number_token
        self.value = int(number_token.value)
        self.unit = unit_token.value

    def __str__(self) -> str:
        return f"TimeLiteral({self.value}{self.unit})"


class SetColor(Node):
    def __init__(self, token: Token, target: All | Int, color: HexLiteral):
        self.token = token
        self.target = target
        self.color = color

    def __str__(self) -> str:
        return f"SetColor({self.target}, {self.color})"


class SetBrightness(Node):
    def __init__(self, token: Token, target: All | Int, brightness: Int):
        self.token = token
        self.target = target
        self.brightness = brightness

    def __str__(self) -> str:
        return f"SetBrightness({self.target}, {self.brightness}%)"


class On(Node):
    def __init__(self, token: Token, target: All | Int):
        self.token = token
        self.target = target

    def __str__(self) -> str:
        return f"On({self.target})"


class Off(Node):
    def __init__(self, token: Token, target: All | Int):
        self.token = token
        self.target = target

    def __str__(self) -> str:
        return f"Off({self.target})"


class Wait(Node):
    def __init__(self, token: Token, duration: TimeLiteral):
        self.token = token
        self.duration = duration

    def __str__(self) -> str:
        return f"Wait({self.duration})"


class Repeat(Node):
    def __init__(self, token: Token, count: Int, nested: list[Node]):
        self.token = token
        self.count = count
        self.nested = nested

    def __str__(self) -> str:
        body = ", ".join(str(n) for n in self.nested)
        return f"Repeat({self.count}, [{body}])"


class NoOp(Node):
    def __str__(self) -> str:
        return "NoOp"
