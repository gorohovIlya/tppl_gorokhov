from .errors import LexicalError
from .token import Token, TokenType

OPERATORS = "+-*/^"
MOD = "mod"
RESERVED_KEYWORDS = {
    "BEGIN": TokenType.BEGIN,
    "END": TokenType.END,
}
WHITESPACE = " \t\r\n"


def is_digit(char: str | None) -> bool:
    return char is not None and "0" <= char <= "9"


def is_letter(char: str | None) -> bool:
    return char is not None and (("a" <= char <= "z") or ("A" <= char <= "Z"))


def is_identifier_start(char: str | None) -> bool:
    return is_letter(char) or char == "_"


def is_identifier_part(char: str | None) -> bool:
    return is_letter(char) or is_digit(char) or char == "_"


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
        while self._current_char is not None and self._current_char in WHITESPACE:
            self.forward()

    def number(self) -> str:
        start = self._pos
        while is_digit(self._current_char):
            self.forward()

        if self._current_char == "." and is_digit(self.peek()):
            self.forward()
            while is_digit(self._current_char):
                self.forward()

        return self._text[start : self._pos]

    def _id(self) -> Token:
        start = self._pos
        line = self._line
        column = self._column

        while is_identifier_part(self._current_char):
            self.forward()

        value = self._text[start : self._pos]
        if value.lower() == "mod":
            return Token(TokenType.OPERATOR, "mod", line, column, start)
        token_type = RESERVED_KEYWORDS.get(value.upper(), TokenType.ID)
        return Token(token_type, value, line, column, start)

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

        if is_identifier_start(char):
            return self._id()

        if char == ":":
            if self.peek() == "=":
                self.forward()
                self.forward()
                return Token(TokenType.ASSIGN, ":=", line, column, pos)
            raise LexicalError("invalid character ':'", line, column)

        if char == ";":
            self.forward()
            return Token(TokenType.SEMI, ";", line, column, pos)

        if char == ".":
            self.forward()
            return Token(TokenType.DOT, ".", line, column, pos)

        if char in OPERATORS:
            self.forward()
            return Token(TokenType.OPERATOR, char, line, column, pos)

        if char == "(":
            self.forward()
            return Token(TokenType.LPAREN, char, line, column, pos)

        if char == ")":
            self.forward()
            return Token(TokenType.RPAREN, char, line, column, pos)

        raise LexicalError(f"invalid character {char!r}", line, column)
