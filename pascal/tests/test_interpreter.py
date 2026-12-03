import pytest

from interpreter.errors import PascalRuntimeError, PascalSyntaxError
from interpreter.interpreter import Interpreter, NodeVisitor
from interpreter.nodes import BinOp, Int, Node, UnaryOp
from interpreter.token import Token, TokenType


def run(code: str):
    return Interpreter().eval(code)


def make_int(value: str = "1") -> Int:
    return Int(Token(TokenType.NUMBER, value))


def make_op(value: str) -> Token:
    return Token(TokenType.OPERATOR, value)


def test_example_1_empty_program():
    assert run("BEGIN\nEND.") == {}


def test_example_2_arithmetic():
    code = """BEGIN
  x := 2 + 3 * (2 + 3);
  y := 2 / 2 - 2 + 3 * ((1 + 1) + (1 + 1));
END."""
    assert run(code) == {"x": 17, "y": 11.0}


def test_example_3_nested_block():
    code = """BEGIN
  y := 2;
  BEGIN
    a := 3;
    a := a;
    b := 10 + a + 10 * y / 4;
    c := a - b
  END;
  x := 11;
END."""
    assert run(code) == {"x": 11, "y": 2}


def test_example_4_unary_and_division():
    code = """BEGIN
  a := -7 / 2;
  b := +3 * -2;
END."""
    assert run(code) == {"a": -3.5, "b": -6}


def test_example_5_float_literals():
    code = """BEGIN
  a := 1.5;
  b := a * 2;
  c := 1 / 4;
  d := a + 1;
  e := 4 / 2
END."""
    assert run(code) == {
        "a": 1.5,
        "b": 3.0,
        "c": 0.25,
        "d": 2.5,
        "e": 2.0,
    }


def test_example_6_assignment_to_outer_scope():
    code = """BEGIN
  x := 1;
  BEGIN
    x := x + 1;
    y := 10
  END;
  z := x
END."""
    assert run(code) == {"x": 2, "z": 2}


def test_example_7_undefined_variable():
    code = """BEGIN
    x := y + 1
END."""
    with pytest.raises(PascalRuntimeError) as exc_info:
        run(code)
    error = exc_info.value
    assert error.category == "runtime"
    assert error.message == "undefined variable 'y'"
    assert (error.line, error.column) == (2, 10)


def test_example_8_division_by_zero():
    code = """BEGIN
    x := 1 / 0
END."""
    with pytest.raises(PascalRuntimeError) as exc_info:
        run(code)
    error = exc_info.value
    assert error.category == "runtime"
    assert error.message == "division by zero"
    assert (error.line, error.column) == (2, 12)


def test_example_9_missing_semicolon():
    code = """BEGIN
    x := 1
    y := 2
END."""
    with pytest.raises(PascalSyntaxError) as exc_info:
        run(code)
    error = exc_info.value
    assert error.category == "syntax"
    assert error.message == "expected ';'"
    assert (error.line, error.column) == (3, 5)


def test_inner_variable_is_not_visible_after_block():
    code = """BEGIN
    BEGIN
        y := 1
    END;
    x := y
END."""
    with pytest.raises(PascalRuntimeError) as exc_info:
        run(code)
    error = exc_info.value
    assert error.message == "undefined variable 'y'"
    assert (error.line, error.column) == (5, 10)


def test_no_shadowing_and_deep_scope_update():
    code = """BEGIN
    x := 1;
    BEGIN
        BEGIN
            x := x + 1
        END
    END;
    y := x
END."""
    assert run(code) == {"x": 2, "y": 2}


def test_identifiers_are_case_sensitive():
    assert run("BEGIN x := 1; X := 2 END.") == {"x": 1, "X": 2}


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("BEGIN a := 1 + 2 END.", {"a": 3}),
        ("BEGIN a := 1 + 2.0 END.", {"a": 3.0}),
        ("BEGIN a := 2 / 2 END.", {"a": 1.0}),
        ("BEGIN a := 10 / 4 END.", {"a": 2.5}),
        ("BEGIN a := -7 / 2 END.", {"a": -3.5}),
        ("BEGIN a := 4 / 2 END.", {"a": 2.0}),
        ("BEGIN a := +3 * -2 END.", {"a": -6}),
        ("BEGIN a := --2 END.", {"a": 2}),
        ("BEGIN a := +-2 END.", {"a": -2}),
        ("BEGIN a := 10 - 2 - 3 END.", {"a": 5}),
        ("BEGIN a := 10 / 2 / 5 END.", {"a": 1.0}),
        ("BEGIN a := (2 + 3) * 4 END.", {"a": 20}),
        ("BEGIN a := 1.5; b := a * 2; c := a + 1 END.", {"a": 1.5, "b": 3.0, "c": 2.5}),
    ],
)
def test_types_and_arithmetic(code, expected):
    result = run(code)
    assert result == expected
    for name, value in expected.items():
        assert type(result[name]) is type(value)


@pytest.mark.parametrize(
    ("code", "line", "column"),
    [
        ("BEGIN x := 1 / 0 END.", 1, 14),
        ("BEGIN x := 1.0 / 0.0 END.", 1, 16),
        ("BEGIN x := 1 / (2 - 2) END.", 1, 14),
        ("BEGIN x := 0 / 0 END.", 1, 14),
    ],
)
def test_division_by_zero_variants(code, line, column):
    with pytest.raises(PascalRuntimeError) as exc_info:
        run(code)
    error = exc_info.value
    assert error.message == "division by zero"
    assert (error.line, error.column) == (line, column)


def test_undefined_variable_position():
    code = "BEGIN x := missing + 1 END."
    with pytest.raises(PascalRuntimeError) as exc_info:
        run(code)
    error = exc_info.value
    assert error.message == "undefined variable 'missing'"
    assert (error.line, error.column) == (1, 12)


def test_power_extension():
    assert run("BEGIN a := 2 ^ 3 END.") == {"a": 8}
    assert run("BEGIN a := 2 ^ 3 ^ 2 END.") == {"a": 512}
    assert run("BEGIN a := -2 ^ 2 END.") == {"a": 4}
    assert run("BEGIN a := 2 ^ -1 END.") == {"a": 0.5}
    assert run("BEGIN a := 9 ^ 0.5 END.") == {"a": 3.0}


def test_power_runtime_errors():
    with pytest.raises(PascalRuntimeError) as exc_info:
        run("BEGIN a := 0 ^ -1 END.")
    error = exc_info.value
    assert error.message == "division by zero"
    assert (error.line, error.column) == (1, 14)

    with pytest.raises(PascalRuntimeError) as exc_info:
        run("BEGIN a := (-1) ^ 0.5 END.")
    error = exc_info.value
    assert error.message == "invalid exponentiation result"
    assert (error.line, error.column) == (1, 17)

    with pytest.raises(PascalRuntimeError) as exc_info:
        run("BEGIN a := 10.0 ^ 10000 END.")
    error = exc_info.value
    assert error.message == "numeric overflow"
    assert (error.line, error.column) == (1, 17)


def test_interpreter_is_reusable_after_errors():
    interpreter = Interpreter()

    with pytest.raises(PascalSyntaxError):
        interpreter.eval("BEGIN x := 1 END")
    assert interpreter.eval("BEGIN y := 2 END.") == {"y": 2}

    with pytest.raises(PascalRuntimeError):
        interpreter.eval("BEGIN x := 1 / 0 END.")
    assert interpreter.eval("BEGIN z := 3 END.") == {"z": 3}


def test_visitor_without_method():
    with pytest.raises(ValueError, match="no visitor for Node"):
        NodeVisitor().visit(Node())


def test_invalid_operator_branches():
    interpreter = Interpreter()
    binop = BinOp(make_int(), make_op("?"), make_int())
    with pytest.raises(ValueError, match="invalid operator"):
        interpreter.visit_binop(binop)

    unary = UnaryOp(make_op("?"), make_int())
    with pytest.raises(ValueError, match="invalid unary operator"):
        interpreter.visit_unaryop(unary)
