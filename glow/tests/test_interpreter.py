import pytest

from glow.errors import GlowRuntimeError
from glow.interpreter import Interpreter
from glow.nodes import NoOp
from glow.token import Token, TokenType

from conftest import FakeBackend


def run(code: str) -> FakeBackend:
    backend = FakeBackend()
    Interpreter(backend).eval(code)
    return backend


def test_full_program():
    backend = run("""
leds 3;
set all color #00aaff;
set 1 brightness 80%;
on all;
off 2;
wait 300ms;
wait 1s;
repeat 2 {
  on 0;
  off 0;
}
""")

    assert backend.inited == [3]
    assert len(backend.leds) == 3
    assert [led.color for led in backend.leds] == ["#00AAFF"] * 3
    assert [led.brightness for led in backend.leds] == [100, 80, 100]
    assert [led.is_on for led in backend.leds] == [False, True, False]
    assert backend.waited == [300, 1000]
    assert backend.applied == [
        [0, 1, 2], [1], [0, 1, 2], [2], [0], [0], [0], [0],
    ]


def test_set_color_single_led():
    backend = run("leds 2; set 1 color #abc123;")

    assert backend.leds[0].color == "#000000"
    assert backend.leds[1].color == "#ABC123"
    assert backend.applied == [[1]]


def test_set_brightness_all():
    backend = run("leds 2; set all brightness 0%;")

    assert [led.brightness for led in backend.leds] == [0, 0]
    assert backend.applied == [[0, 1]]


def test_repeat_zero_does_not_execute_body():
    backend = run("leds 1; repeat 0 { on 0; }")

    assert backend.applied == []
    assert backend.leds[0].is_on is False


def test_invalid_led_count():
    with pytest.raises(GlowRuntimeError) as exc:
        run("leds 0;")

    assert exc.value.category == "runtime"
    assert exc.value.message == "LED count must be greater than 0"
    assert (exc.value.line, exc.value.column) == (1, 6)


def test_negative_led_count_is_lexer_error_not_runtime():
    from glow.errors import LexicalError

    with pytest.raises(LexicalError):
        run("leds -3;")


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("leds 2; on 2;", "LED index 2 out of range (0..1)"),
        ("leds 1; off 7;", "LED index 7 out of range (0..0)"),
        ("leds 2; set 5 color #000000;", "LED index 5 out of range (0..1)"),
        ("leds 2; set 9 brightness 10%;", "LED index 9 out of range (0..1)"),
    ],
)
def test_led_index_out_of_range(code, message):
    with pytest.raises(GlowRuntimeError) as exc:
        run(code)

    assert exc.value.message == message


@pytest.mark.parametrize("brightness", ["101", "150"])
def test_brightness_too_high(brightness):
    with pytest.raises(GlowRuntimeError) as exc:
        run(f"leds 1; set all brightness {brightness}%;")

    assert exc.value.message == f"brightness {brightness}% out of range (0..100%)"
    assert (exc.value.line, exc.value.column) == (1, 28)


def test_invalid_target_directly():
    bad_target = type(
        "BadTarget", (), {"token": Token(TokenType.EOF, "", 4, 2)}
    )()

    with pytest.raises(GlowRuntimeError) as exc:
        Interpreter(FakeBackend())._resolve_indicies(bad_target)

    assert exc.value.message == "invalid target"
    assert (exc.value.line, exc.value.column) == (4, 2)


def test_missing_visitor():
    with pytest.raises(ValueError, match="no visitor for NoOp"):
        Interpreter(FakeBackend()).visit(NoOp())
