from .errors import LexicalError
from .token import Token, TokenType

RESERVED_KEYWORDS = {
    "leds": TokenType.LEDS,
    "set": TokenType.SET,
    "all": TokenType.ALL,
    "color": TokenType.COLOR,
    "brightness": TokenType.BRIGHTNESS,
    "on": TokenType.ON,
    "off": TokenType.OFF,
    "wait": TokenType.WAIT,
    "repeat": TokenType.REPEAT,
    "ms": TokenType.TIME_UNIT,
    "s": TokenType.TIME_UNIT,
}
WHITESPACE = " \t\r\n"


def is_digit(char: str | None) -> bool:
    return char is not None and "0" <= char <= "9"


def is_letter(char: str | None) -> bool:
    return char is not None and (("a" <= char <= "z") or ("A" <= char <= "Z"))


class Lexer:
    def __init__(self):
        self._text = ""
        self._pos = 0
        self._line = 1
        self._column = 1
        self._current_char: str | None = None

    def init(self, text: str):
        self._text = text
        self._pos = 0
        self._line = 1
        self._column = 1
        self._current_char = self._text[0] if self._text else None

    def forward(self):
        if self._current_char is None:
            return

        char = self._current_char
        self._pos += 1
        if char == "\n":
            self._line += 1
            self._column = 1
        else:
            self._column += 1

        if self._pos >= len(self._text):
            self._current_char = None
        else:
            self._current_char = self._text[self._pos]

    def peek(self) -> str | None:
        peek_pos = self._pos + 1
        if peek_pos >= len(self._text):
            return None
        return self._text[peek_pos]

    def skip(self):
        while self._current_char is not None:
            if self._current_char in WHITESPACE:
                self.forward()
            elif self._current_char == "/" and self.peek() == "/":
                while self._current_char is not None and self._current_char != "\n":
                    self.forward()
            else:
                break

    def number(self) -> str:
        start = self._pos
        while is_digit(self._current_char):
            self.forward()
        return self._text[start : self._pos]

    def hex_literal(self) -> str:
        start = self._pos
        line, column = self._line, self._column
        self.forward()
        while (
            self._current_char is not None
            and self._current_char in "0123456789abcdefABCDEF"
        ):
            self.forward()

        value = self._text[start : self._pos]
        if len(value) != 7:
            raise LexicalError(
                f"invalid color literal {value!r}: expected 6 hex digits",
                line,
                column,
            )
        return value

    def keyword(self) -> str:
        start = self._pos
        while is_letter(self._current_char):
            self.forward()
        return self._text[start : self._pos]

    def next(self) -> Token:
        self.skip()
        line = self._line
        column = self._column
        pos = self._pos

        if self._current_char is None:
            return Token(TokenType.EOF, "", line, column, pos)

        char = self._current_char

        if is_digit(char):
            return Token(TokenType.NUMBER, self.number(), line, column, pos)

        if is_letter(char):
            value = self.keyword()
            token_type = RESERVED_KEYWORDS.get(value)
            if token_type is None:
                raise LexicalError(f"unknown keyword {value!r}", line, column)
            return Token(token_type, value, line, column, pos)

        if char == "#":
            return Token(TokenType.HEXLITERAL, self.hex_literal(), line, column, pos)

        if char == "%":
            self.forward()
            return Token(TokenType.PERCENT, "%", line, column, pos)

        if char == ";":
            self.forward()
            return Token(TokenType.SEMI, ";", line, column, pos)

        if char == "{":
            self.forward()
            return Token(TokenType.LPAREN, char, line, column, pos)

        if char == "}":
            self.forward()
            return Token(TokenType.RPAREN, char, line, column, pos)

        raise LexicalError(f"invalid character {char!r}", line, column)
