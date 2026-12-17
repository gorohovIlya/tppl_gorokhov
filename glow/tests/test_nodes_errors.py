import pytest

from glow.errors import GlowError, GlowRuntimeError, GlowSyntaxError, LexicalError
from glow.nodes import (
    Int,
    Program,
    Repeat,
    SetBrightness,
    SetColor,
    TimeLiteral,
    NoOp,
    Off,
    On,
    Wait,
    All,
    HexLiteral,
)
from glow.token import Token, TokenType


def token(type_: TokenType, value: str, line: int = 1, column: int = 1) -> Token:
    return Token(type_, value, line, column, 0)


@pytest.mark.parametrize(
    ("error_class", "category"),
    [
        (LexicalError, "lexical"),
        (GlowSyntaxError, "syntax"),
        (GlowRuntimeError, "runtime"),
    ],
)
def test_error_formatting(error_class, category):
    error = error_class("что-то не так", 3, 7)

    assert isinstance(error, GlowError)
    assert str(error) == "что-то не так"
    assert error.category == category
    assert error.message == "что-то не так"
    assert (error.line, error.column) == (3, 7)
    assert error.format("script.glow") == "script.glow:3:7: lexical: что-то не так".replace(
        "lexical", category
    )


def test_node_string_representations():
    count = Int(token(TokenType.NUMBER, "3"))
    all_target = All(token(TokenType.ALL, "all"))
    one = Int(token(TokenType.NUMBER, "1"))
    color = HexLiteral(token(TokenType.HEXLITERAL, "#00AAFF"))
    brightness = Int(token(TokenType.NUMBER, "50"))
    duration = TimeLiteral(
        token(TokenType.NUMBER, "10"), token(TokenType.TIME_UNIT, "ms")
    )

    assert str(count) == "Int(3)"
    assert str(all_target) == "All"
    assert str(color) == "HexLiteral(#00AAFF)"
    assert str(duration) == "TimeLiteral(10ms)"
    assert str(SetColor(token(TokenType.SET, "set"), all_target, color)) == (
        "SetColor(All, HexLiteral(#00AAFF))"
    )
    assert str(SetBrightness(token(TokenType.SET, "set"), one, brightness)) == (
        "SetBrightness(Int(1), Int(50)%)"
    )
    assert str(On(token(TokenType.ON, "on"), one)) == "On(Int(1))"
    assert str(Off(token(TokenType.OFF, "off"), all_target)) == "Off(All)"
    assert str(Wait(token(TokenType.WAIT, "wait"), duration)) == "Wait(TimeLiteral(10ms))"

    repeat = Repeat(token(TokenType.REPEAT, "repeat"), Int(token(TokenType.NUMBER, "2")), [
        On(token(TokenType.ON, "on"), one),
        Off(token(TokenType.OFF, "off"), one),
    ])
    assert str(repeat) == "Repeat(Int(2), [On(Int(1)), Off(Int(1))])"

    program = Program(count, [repeat])
    assert str(program) == "Program(leds=Int(3), [Repeat(Int(2), [On(Int(1)), Off(Int(1))])])"
    assert str(NoOp()) == "NoOp"
