from interpreter.nodes import (
    Assign,
    BinOp,
    Compound,
    Float,
    Int,
    Node,
    NoOp,
    Number,
    UnaryOp,
    Variable,
)
from interpreter.token import Token, TokenType


def make_token(type_, value, line=1, column=1, pos=0):
    return Token(type_, value, line, column, pos)


def test_token_string_and_repr():
    token = make_token(TokenType.ID, "x", 2, 3, 4)
    assert str(token) == "Token(ID, 'x', line=2, column=3, pos=4)"
    assert repr(token) == str(token)


def test_number_nodes_strings():
    int_token = make_token(TokenType.NUMBER, "2")
    float_token = make_token(TokenType.NUMBER, "2.5")

    assert "Number" in str(Number(int_token))
    assert "Int" in str(Int(int_token))
    assert "Float" in str(Float(float_token))


def test_expression_nodes_strings():
    left = Int(make_token(TokenType.NUMBER, "2"))
    right = Int(make_token(TokenType.NUMBER, "3"))
    op = make_token(TokenType.OPERATOR, "+")
    binop = BinOp(left, op, right)
    unary = UnaryOp(make_token(TokenType.OPERATOR, "-"), right)

    assert str(binop) == f"BinOp+ ({left}, {right})"
    assert str(unary) == f"UnaryOp- ({right})"


def test_variable_and_assign_strings():
    variable = Variable(make_token(TokenType.ID, "x", 1, 2))
    right = Int(make_token(TokenType.NUMBER, "1"))
    assign = Assign(
        variable,
        make_token(TokenType.ASSIGN, ":="),
        right,
    )

    assert variable.name == "x"
    assert str(variable) == "Variable (x)"
    assert ":=" not in str(assign)
    assert str(assign) == f"Assign (`{variable}`, `{right}`)"


def test_compound_and_empty_nodes():
    compound = Compound()
    no_op = NoOp()
    compound.children.append(no_op)

    assert compound.children == [no_op]
    assert isinstance(no_op, Node)
