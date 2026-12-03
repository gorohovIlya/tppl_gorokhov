import pytest

from interpreter.errors import LexicalError
from interpreter.lexer import Lexer
from interpreter.token import TokenType


def lex(code: str):
    lexer = Lexer()
    lexer.init(code)
    tokens = []
    while True:
        token = lexer.next()
        tokens.append(token)
        if token.type_ == TokenType.EOF:
            return tokens


def token_pairs(code: str):
    return [(token.type_, token.value) for token in lex(code)]


def test_all_token_types_and_values():
    tokens = token_pairs("BEGIN End _name name1 12 12.75 + - * / ^ := ; ( ) .")
    assert tokens == [
        (TokenType.BEGIN, "BEGIN"),
        (TokenType.END, "End"),
        (TokenType.ID, "_name"),
        (TokenType.ID, "name1"),
        (TokenType.NUMBER, "12"),
        (TokenType.NUMBER, "12.75"),
        (TokenType.OPERATOR, "+"),
        (TokenType.OPERATOR, "-"),
        (TokenType.OPERATOR, "*"),
        (TokenType.OPERATOR, "/"),
        (TokenType.OPERATOR, "^"),
        (TokenType.ASSIGN, ":="),
        (TokenType.SEMI, ";"),
        (TokenType.LPAREN, "("),
        (TokenType.RPAREN, ")"),
        (TokenType.DOT, "."),
        (TokenType.EOF, ""),
    ]


def test_keywords_are_case_insensitive():
    assert [type_ for type_, _ in token_pairs("begin BeGiN end EnD")] == [
        TokenType.BEGIN,
        TokenType.BEGIN,
        TokenType.END,
        TokenType.END,
        TokenType.EOF,
    ]


def test_keyword_prefixes_are_identifiers():
    assert token_pairs("BEGINNING ENDING") == [
        (TokenType.ID, "BEGINNING"),
        (TokenType.ID, "ENDING"),
        (TokenType.EOF, ""),
    ]


def test_identifiers_are_case_sensitive():
    tokens = lex("x X x1 _x")
    assert [(token.type_, token.value) for token in tokens[:-1]] == [
        (TokenType.ID, "x"),
        (TokenType.ID, "X"),
        (TokenType.ID, "x1"),
        (TokenType.ID, "_x"),
    ]


@pytest.mark.parametrize(
    ("code", "value"),
    [
        ("0", "0"),
        ("12", "12"),
        ("0.5", "0.5"),
        ("12.75", "12.75"),
        ("001", "001"),
    ],
)
def test_number_variants(code, value):
    assert token_pairs(code) == [
        (TokenType.NUMBER, value),
        (TokenType.EOF, ""),
    ]


def test_trailing_dot_is_not_part_of_number():
    assert token_pairs("5.") == [
        (TokenType.NUMBER, "5"),
        (TokenType.DOT, "."),
        (TokenType.EOF, ""),
    ]
    assert token_pairs("12..34") == [
        (TokenType.NUMBER, "12"),
        (TokenType.DOT, "."),
        (TokenType.DOT, "."),
        (TokenType.NUMBER, "34"),
        (TokenType.EOF, ""),
    ]
    assert token_pairs("5.a") == [
        (TokenType.NUMBER, "5"),
        (TokenType.DOT, "."),
        (TokenType.ID, "a"),
        (TokenType.EOF, ""),
    ]


def test_leading_dot_is_separate_token():
    assert token_pairs(".5") == [
        (TokenType.DOT, "."),
        (TokenType.NUMBER, "5"),
        (TokenType.EOF, ""),
    ]


def test_assign_and_invalid_colon():
    assert token_pairs(":=") == [(TokenType.ASSIGN, ":="), (TokenType.EOF, "")]

    with pytest.raises(LexicalError) as exc_info:
        lex(":")
    error = exc_info.value
    assert error.category == "lexical"
    assert error.message == "invalid character ':'"
    assert (error.line, error.column) == (1, 1)

    with pytest.raises(LexicalError) as exc_info:
        lex(":x")
    assert (exc_info.value.line, exc_info.value.column) == (1, 1)


@pytest.mark.parametrize("char", ["&", "@", "{", "}", "\\", "?", "$"])
def test_invalid_characters(char):
    with pytest.raises(LexicalError) as exc_info:
        lex(char)
    error = exc_info.value
    assert error.category == "lexical"
    assert error.message == f"invalid character {char!r}"
    assert (error.line, error.column) == (1, 1)


def test_unicode_is_not_an_identifier():
    with pytest.raises(LexicalError) as exc_info:
        lex("BEGIN\n  π := 1")
    error = exc_info.value
    assert error.category == "lexical"
    assert (error.line, error.column) == (2, 3)


def test_whitespace_and_positions():
    tokens = lex(" \t\r\n BEGIN \n\t END ")
    begin, end, eof = tokens
    assert begin.type_ is TokenType.BEGIN
    assert (begin.line, begin.column) == (2, 2)
    assert end.type_ is TokenType.END
    assert (end.line, end.column) == (3, 3)
    assert eof.type_ is TokenType.EOF
    assert (eof.line, eof.column) == (3, 7)


def test_token_positions_and_eof():
    tokens = lex("BEGIN\n  x := 12.5\nEND.")
    begin, variable, assign, number, end, dot, eof = tokens

    assert (begin.line, begin.column) == (1, 1)
    assert (variable.line, variable.column) == (2, 3)
    assert (assign.line, assign.column) == (2, 5)
    assert (number.line, number.column) == (2, 8)
    assert (end.line, end.column) == (3, 1)
    assert (dot.line, dot.column) == (3, 4)
    assert (eof.line, eof.column) == (3, 5)


def test_eof_positions():
    empty_eof = lex("")[0]
    assert (empty_eof.line, empty_eof.column) == (1, 1)

    newline_eof = lex("BEGIN\n")[-1]
    assert (newline_eof.line, newline_eof.column) == (2, 1)


def test_peek_and_forward_at_eof():
    lexer = Lexer()
    lexer.init("a")
    assert lexer.peek() is None
    assert lexer.next().value == "a"
    lexer.forward()
    assert lexer._current_char is None
    lexer.forward()
    lexer.skip()
    assert lexer.next().type_ is TokenType.EOF


def test_exponent_notation_is_not_supported():
    assert token_pairs("1e3") == [
        (TokenType.NUMBER, "1"),
        (TokenType.ID, "e3"),
        (TokenType.EOF, ""),
    ]
