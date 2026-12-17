from .errors import GlowRuntimeError
from .nodes import (
    All,
    Int,
    Node,
    Off,
    On,
    Program,
    Repeat,
    SetBrightness,
    SetColor,
    Wait,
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
    def __init__(self, backend):
        self.parser = Parser()
        self.backend = backend
        self.led_count: int = 0

        self.duration_mapping = {"s": 1000, "ms": 1, "us": 1000000}

    def _resolve_indicies(self, target: All | Int) -> list[int]:
        if isinstance(target, All):
            return list(range(self.led_count))
        if isinstance(target, Int):
            idx = target.value
            if 0 <= idx < self.led_count:
                return [idx]
            raise GlowRuntimeError(
                f"LED index {idx} out of range (0..{self.led_count - 1})",
                target.token.line,
                target.token.column,
            )
        raise GlowRuntimeError("invalid target", target.token.line, target.token.column)

    def _duration_to_ms(self, duration: int, unit: str):
        return duration * self.duration_mapping[unit]

    def eval(self, code: str):
        tree = self.parser.parse(code)
        return self.visit(tree)

    def visit_program(self, node: Program):
        if node.count.value <= 0:
            raise GlowRuntimeError(
                "LED count must be greater than 0",
                node.count.token.line,
                node.count.token.column,
            )
        self.led_count = node.count.value
        self.backend.init_leds(self.led_count)
        for statement in node.statements:
            self.visit(statement)

    def visit_setcolor(self, node: SetColor):
        indicies = self._resolve_indicies(node.target)
        hex_color = node.color.value.upper()
        for i in indicies:
            self.backend.leds[i].color = hex_color
        self.backend.apply_changes(indicies)

    def visit_setbrightness(self, node: SetBrightness):
        brightness = node.brightness.value
        if not (0 <= brightness <= 100):
            raise GlowRuntimeError(
                f"brightness {brightness}% out of range (0..100%)",
                node.brightness.token.line,
                node.brightness.token.column,
            )
        indices = self._resolve_indicies(node.target)
        for i in indices:
            self.backend.leds[i].brightness = brightness
        self.backend.apply_changes(indices)

    def visit_on(self, node: On):
        indicies = self._resolve_indicies(node.target)
        for i in indicies:
            self.backend.leds[i].is_on = True
        self.backend.apply_changes(indicies)

    def visit_off(self, node: Off):
        indicies = self._resolve_indicies(node.target)
        for i in indicies:
            self.backend.leds[i].is_on = False
        self.backend.apply_changes(indicies)

    def visit_wait(self, node: Wait):
        duration = node.duration.value
        unit = node.duration.unit
        duration_ms = self._duration_to_ms(duration, unit)
        self.backend.wait(duration_ms)

    def visit_repeat(self, node: Repeat):
        for _ in range(node.count.value):
            for statement in node.nested:
                self.visit(statement)
