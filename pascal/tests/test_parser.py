import pytest

from interpreter.errors import LexicalError, PascalSyntaxError
from interpreter.nodes import (
    Assign,
    BinOp,
    Compound,
    Float,
    Int,
    NoOp,
    UnaryOp,
    Variable,
)
from interpreter.parser import Parser
from interpreter.token import Token, TokenType


def parse(code: str):
    return Parser().parse(code)


def test_empty_program_parses_empty_statement():
    tree = parse("BEGIN\nEND.")
    assert isinstance(tree, Compound)
    assert len(tree.children) == 1
    assert isinstance(tree.children[0], NoOp)


def test_empty_statements_and_extra_semicolons():
    tree = parse("BEGIN ; ; END.")
    assert len(tree.children) == 3
    assert all(isinstance(child, NoOp) for child in tree.children)


def test_trailing_semicolon_is_allowed():
    tree = parse("BEGIN x := 1; END.")
    assert isinstance(tree.children[0], Assign)
    assert isinstance(tree.children[1], NoOp)


def test_assignment_ast():
    tree = parse("BEGIN x := 2 + 3 * (4 - 1); END.")
    assign = tree.children[0]
    assert isinstance(assign, Assign)
    assert isinstance(assign.left, Variable)
    assert assign.left.name == "x"
    assert assign.token.type_ is TokenType.ASSIGN

    right = assign.right
    assert isinstance(right, BinOp)
    assert right.op.value == "+"
    assert isinstance(right.left, Int)
    assert isinstance(right.right, BinOp)
    assert right.right.op.value == "*"
    assert isinstance(right.right.right, BinOp)
    assert right.right.right.op.value == "-"


def test_nested_compound_statement():
    tree = parse("BEGIN BEGIN x := 1 END END.")
    assert len(tree.children) == 1
    inner = tree.children[0]
    assert isinstance(inner, Compound)
    assert isinstance(inner.children[0], Assign)


def test_operator_precedence():
    tree = parse("BEGIN x := 2 + 3 * 4 END.")
    expression = tree.children[0].right
    assert expression.op.value == "+"
    assert expression.right.op.value == "*"

    tree = parse("BEGIN x := 2 * 3 + 4 END.")
    expression = tree.children[0].right
    assert expression.op.value == "+"
    assert expression.left.op.value == "*"


def test_left_associativity():
    tree = parse("BEGIN x := 1 - 2 - 3 END.")
    expression = tree.children[0].right
    assert expression.op.value == "-"
    assert expression.left.op.value == "-"
    assert isinstance(expression.left.left, Int)
    assert isinstance(expression.left.right, Int)
    assert isinstance(expression.right, Int)

    tree = parse("BEGIN x := 8 / 4 / 2 END.")
    expression = tree.children[0].right
    assert expression.op.value == "/"
    assert expression.left.op.value == "/"


def test_parentheses():
    tree = parse("BEGIN x := (2 + 3) * 4 END.")
    expression = tree.children[0].right
    assert expression.op.value == "*"
    assert expression.left.op.value == "+"


def test_unary_operators():
    tree = parse("BEGIN x := -2 + +3 * --4 END.")
    expression = tree.children[0].right
    assert expression.op.value == "+"
    assert isinstance(expression.left, UnaryOp)
    assert expression.left.op.value == "-"

    multiplication = expression.right
    assert isinstance(multiplication, BinOp)
    assert multiplication.op.value == "*"
    assert isinstance(multiplication.left, UnaryOp)
    assert multiplication.left.op.value == "+"
    assert isinstance(multiplication.right, UnaryOp)
    assert multiplication.right.op.value == "-"
    assert isinstance(multiplication.right.operand, UnaryOp)


def test_power_is_right_associative():
    tree = parse("BEGIN x := 2 ^ 3 ^ 2 END.")
    expression = tree.children[0].right
    assert expression.op.value == "^"
    assert expression.right.op.value == "^"


def test_power_and_unary_interaction():
    tree = parse("BEGIN x := -2 ^ 2 END.")
    expression = tree.children[0].right
    assert isinstance(expression, BinOp)
    assert expression.op.value == "^"
    assert isinstance(expression.left, UnaryOp)
    assert expression.left.op.value == "-"


def test_integer_and_float_literals():
    tree = parse("BEGIN x := 1.5; y := 2 END.")
    assert isinstance(tree.children[0].right, Float)
    assert isinstance(tree.children[1].right, Int)


def test_variable_names_are_preserved():
    tree = parse("BEGIN Value := 1; value := 2 END.")
    assert tree.children[0].left.name == "Value"
    assert tree.children[1].left.name == "value"


@pytest.mark.parametrize(
    ("code", "message", "position"),
    [
        ("END.", "expected 'BEGIN'", (1, 1)),
        ("BEGIN.", "expected 'END'", (1, 6)),
        ("BEGIN END", "expected '.'", (1, 10)),
        (
            "BEGIN\n    x := 1\n    y := 2\nEND.",
            "expected ';'",
            (3, 5),
        ),
        ("BEGIN x := END.", "expected expression", (1, 12)),
        ("BEGIN x := (1 + 2 END.", "expected ')'", (1, 19)),
        ("BEGIN 1 END.", "unexpected token '1'", (1, 7)),
        ("", "expected 'BEGIN'", (1, 1)),
        ("BEGIN x := 1", "expected 'END'", (1, 13)),
        ("BEGIN x 1 END.", "expected ':='", (1, 9)),
    ],
)
def test_syntax_errors(code, message, position):
    with pytest.raises(PascalSyntaxError) as exc_info:
        parse(code)
    error = exc_info.value
    assert error.category == "syntax"
    assert error.message == message
    assert (error.line, error.column) == position


def test_unexpected_token_after_program():
    with pytest.raises(PascalSyntaxError) as exc_info:
        parse("BEGIN END. x")
    error = exc_info.value
    assert error.message == "unexpected token 'x'"
    assert (error.line, error.column) == (1, 12)


def test_lexical_errors_propagate_from_parser():
    with pytest.raises(LexicalError):
        parse("BEGIN @ END.")


def test_parser_is_reusable_after_error():
    parser = Parser()
    with pytest.raises(PascalSyntaxError):
        parser.parse("BEGIN x := END.")
    tree = parser.parse("BEGIN y := 2 END.")
    assert isinstance(tree.children[0], Assign)


def test_parser_private_edge_branches():
    parser = Parser()
    parser.parse("BEGIN END.")
    parser._advance()
    parser._advance()

    eof_error = parser._unexpected_token(Token(TokenType.EOF, "", 2, 3))
    assert eof_error.message == "unexpected end of file"
    assert (eof_error.line, eof_error.column) == (2, 3)
