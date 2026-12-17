import pytest

from glow.errors import GlowSyntaxError, LexicalError
from glow.nodes import (
    All,
    HexLiteral,
    Int,
    Off,
    On,
    Program,
    Repeat,
    SetBrightness,
    SetColor,
    Wait,
)
from glow.parser import Parser


VALID_PROGRAM = """
leds 3; // три светодиода
set all color #00AAFF;
set 1 brightness 50%;
on all;
off 2;
wait 10ms;
repeat 2 {
  on 0;
  wait 1s;
  off 0;
}
"""


def test_parse_valid_program():
    program = Parser().parse(VALID_PROGRAM)

    assert isinstance(program, Program)
    assert program.count.value == 3
    assert len(program.statements) == 6

    set_color, set_brightness, on, off, wait, repeat = program.statements

    assert isinstance(set_color, SetColor)
    assert isinstance(set_color.target, All)
    assert set_color.color.value == "#00AAFF"

    assert isinstance(set_brightness, SetBrightness)
    assert isinstance(set_brightness.target, Int)
    assert set_brightness.target.value == 1
    assert set_brightness.brightness.value == 50

    assert isinstance(on, On) and isinstance(on.target, All)
    assert isinstance(off, Off) and off.target.value == 2

    assert isinstance(wait, Wait)
    assert (wait.duration.value, wait.duration.unit) == (10, "ms")

    assert isinstance(repeat, Repeat)
    assert repeat.count.value == 2
    assert [type(node) for node in repeat.nested] == [On, Wait, Off]
    assert repeat.nested[1].duration.unit == "s"


def test_parse_minimal_program():
    program = Parser().parse("leds 1;")

    assert program.count.value == 1
    assert program.statements == []


def test_parse_empty_repeat_body():
    program = Parser().parse("leds 1; repeat 3 {}")

    assert program.statements[0].nested == []
    assert program.statements[0].count.value == 3


def test_parse_propagates_lexical_error():
    with pytest.raises(LexicalError, match="unknown keyword"):
        Parser().parse("leds 1; foo")


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("", "expected 'leds'"),
        ("set all color #000000;", "expected 'leds'"),
        ("leds;", "expected number"),
        ("leds 0", "expected ';'"),
        ("leds 1; set;", "expected 'all' or LED index"),
        ("leds 1; set all;", "expected 'color' or 'brightness'"),
        ("leds 1; set all color all;", "expected hex color literal"),
        ("leds 1; set all color #000000", "expected ';'"),
        ("leds 1; set all brightness 50;", "expected '%'"),
        ("leds 1; set all brightness 50%", "expected ';'"),
        ("leds 1; on;", "expected 'all' or LED index"),
        ("leds 1; on 0", "expected ';'"),
        ("leds 1; off color;", "expected 'all' or LED index"),
        ("leds 1; off 0", "expected ';'"),
        ("leds 1; wait 10;", "expected time unit ('ms', 's', 'us')"),
        ("leds 1; wait ms;", "expected number"),
        ("leds 1; wait 10ms", "expected ';'"),
        ("leds 1; repeat;", "expected number"),
        ("leds 1; repeat 2 on 0;", "expected '{'"),
        ("leds 1; repeat 2 { on 0;", "expected '}'"),
        ("leds 1; repeat 2 {", "expected '}'"),
        ("leds 1; }", "unexpected token '}'"),
        ("leds 1;;", "unexpected token ';'"),
        ("leds 1; %", "unexpected token '%'"),
    ],
)
def test_syntax_errors(code, message):
    with pytest.raises(GlowSyntaxError) as exc:
        Parser().parse(code)

    assert exc.value.category == "syntax"
    assert exc.value.message == message


def test_unexpected_end_of_file():
    parser = Parser()
    parser.parse("leds 1;")

    with pytest.raises(GlowSyntaxError, match="unexpected end of file"):
        parser.statement()
