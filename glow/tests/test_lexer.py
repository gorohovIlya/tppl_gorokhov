import pytest

from glow.errors import LexicalError
from glow.lexer import Lexer, is_digit, is_letter
from glow.token import Token, TokenType


@pytest.mark.parametrize(
    ("char", "expected"),
    [(None, False), ("/", False), ("a", False), ("9", True), ("0", True)],
)
def test_is_digit(char, expected):
    assert is_digit(char) is expected


@pytest.mark.parametrize(
    ("char", "expected"),
    [(None, False), ("1", False), ("#", False), ("a", True), ("Z", True)],
)
def test_is_letter(char, expected):
    assert is_letter(char) is expected


def test_all_keywords_and_literals():
    text = (
        "leds set all color brightness on off wait repeat ms s "
        "123 456 #A1b2C3 % ; { }"
    )
    lexer = Lexer()
    lexer.init(text)
    tokens = []
    while True:
        token = lexer.next()
        if token.type_ == TokenType.EOF:
            break
        tokens.append(token)
    result = [(token.type_, token.value) for token in tokens]

    assert result == [
        (TokenType.LEDS, "leds"),
        (TokenType.SET, "set"),
        (TokenType.ALL, "all"),
        (TokenType.COLOR, "color"),
        (TokenType.BRIGHTNESS, "brightness"),
        (TokenType.ON, "on"),
        (TokenType.OFF, "off"),
        (TokenType.WAIT, "wait"),
        (TokenType.REPEAT, "repeat"),
        (TokenType.TIME_UNIT, "ms"),
        (TokenType.TIME_UNIT, "s"),
        (TokenType.NUMBER, "123"),
        (TokenType.NUMBER, "456"),
        (TokenType.HEXLITERAL, "#A1b2C3"),
        (TokenType.PERCENT, "%"),
        (TokenType.SEMI, ";"),
        (TokenType.LPAREN, "{"),
        (TokenType.RPAREN, "}"),
    ]


def test_empty_text_returns_eof():
    lexer = Lexer()
    lexer.init("")
    token = lexer.next()

    assert (token.type_, token.value, token.line, token.column, token.pos) == (
        TokenType.EOF,
        "",
        1,
        1,
        0,
    )
    assert str(token) == "Token(EOF, '', line=1, column=1, pos=0)"
    assert repr(token) == str(token)


def test_forward_peek_and_skip_comments():
    lexer = Lexer()
    lexer.init(" // комментарий\n\t on 0;")

    token = lexer.next()

    assert token.type_ == TokenType.ON
    assert (token.line, token.column, token.pos) == (2, 3, 18)


def test_forward_on_eof_is_noop():
    lexer = Lexer()
    lexer.init("")
    lexer.forward()
    assert lexer.next().type_ == TokenType.EOF


def test_newline_in_comment_is_counted():
    lexer = Lexer()
    lexer.init("// comment\nset")

    token = lexer.next()

    assert token.type_ == TokenType.SET
    assert (token.line, token.column) == (2, 1)


@pytest.mark.parametrize("text", ["#12345", "#1234567", "#ZZZZZZ", "#"])
def test_invalid_hex_literal(text):
    lexer = Lexer()
    lexer.init(text)

    with pytest.raises(LexicalError) as exc:
        lexer.next()

    assert exc.value.category == "lexical"
    assert exc.value.line == 1
    assert exc.value.column == 1
    assert "invalid color literal" in exc.value.message
    assert exc.value.format("script.glow") == (
        f"script.glow:1:1: lexical: {exc.value.message}"
    )


@pytest.mark.parametrize("text", ["foo", "led"])
def test_unknown_keyword(text):
    lexer = Lexer()
    lexer.init(text)

    with pytest.raises(LexicalError, match="unknown keyword"):
        lexer.next()


@pytest.mark.parametrize("text", ["@", ":", "=", "$", "_", "/"])
def test_invalid_character(text):
    lexer = Lexer()
    lexer.init(text)

    with pytest.raises(LexicalError, match="invalid character"):
        lexer.next()
