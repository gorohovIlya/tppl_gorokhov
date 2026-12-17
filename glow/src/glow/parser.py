from .errors import GlowSyntaxError
from .lexer import Lexer
from .nodes import (
    All,
    HexLiteral,
    Int,
    Node,
    Off,
    On,
    Program,
    Repeat,
    SetBrightness,
    SetColor,
    TimeLiteral,
    Wait,
)
from .token import Token, TokenType

_TOKEN_DESCRIPTIONS = {
    TokenType.LEDS: "'leds'",
    TokenType.SET: "'set'",
    TokenType.ALL: "'all'",
    TokenType.COLOR: "'color'",
    TokenType.BRIGHTNESS: "'brightness'",
    TokenType.ON: "'on'",
    TokenType.OFF: "'off'",
    TokenType.WAIT: "'wait'",
    TokenType.REPEAT: "'repeat'",
    TokenType.NUMBER: "number",
    TokenType.HEXLITERAL: "hex color literal",
    TokenType.TIME_UNIT: "time unit ('ms', 's', 'us')",
    TokenType.SEMI: "';'",
    TokenType.LPAREN: "'{'",
    TokenType.RPAREN: "'}'",
    TokenType.EOF: "end of file",
    TokenType.PERCENT: "'%'",
}


class Parser:
    def __init__(self):
        self._lexer: Lexer = Lexer()
        self._tokens: list[Token] = []
        self._pos: int = 0
        self._current_token: Token = Token(TokenType.EOF, "")
        self.mapping = {
            TokenType.SET: self.set_statement,
            TokenType.ON: self.turn_on,
            TokenType.OFF: self.turn_off,
            TokenType.WAIT: self.wait_statement,
            TokenType.REPEAT: self.repeat_statement,
        }

    def _tokenize(self, code: str) -> list[Token]:
        self._lexer.init(code)
        tokens = []
        while True:
            token = self._lexer.next()
            tokens.append(token)
            if token.type_ == TokenType.EOF:
                return tokens

    def _advance(self):
        if self._pos < len(self._tokens) - 1:
            self._pos += 1
            self._current_token = self._tokens[self._pos]

    def _expect(self, type_: TokenType) -> Token:
        token = self._current_token
        if token.type_ != type_:
            raise GlowSyntaxError(
                f"expected {_TOKEN_DESCRIPTIONS[type_]}",
                token.line,
                token.column,
            )
        self._advance()
        return token

    def _expect_int(self) -> Int:
        return Int(self._expect(TokenType.NUMBER))

    def _unexpected_token(self, token: Token) -> GlowSyntaxError:
        if token.type_ == TokenType.EOF:
            return GlowSyntaxError(
                "unexpected end of file",
                token.line,
                token.column,
            )
        return GlowSyntaxError(
            f"unexpected token {token.value!r}",
            token.line,
            token.column,
        )

    def target(self) -> All | Int:
        token = self._current_token
        if token.type_ == TokenType.ALL:
            return All(self._expect(TokenType.ALL))
        if token.type_ == TokenType.NUMBER:
            return self._expect_int()
        raise GlowSyntaxError(
            "expected 'all' or LED index",
            token.line,
            token.column,
        )

    def statement(self) -> Node:
        handler = self.mapping.get(self._current_token.type_)
        if handler is None:
            raise self._unexpected_token(self._current_token)
        return handler()

    def statement_list(self, stop_tokens: tuple[TokenType, ...]) -> list[Node]:
        results: list[Node] = []
        while self._current_token.type_ not in stop_tokens:
            results.append(self.statement())
        return results

    def set_statement(self):
        set_token = self._expect(TokenType.SET)
        target = self.target()
        if self._current_token.type_ == TokenType.COLOR:
            self._expect(TokenType.COLOR)
            color = HexLiteral(self._expect(TokenType.HEXLITERAL))
            self._expect(TokenType.SEMI)
            return SetColor(set_token, target, color)

        if self._current_token.type_ == TokenType.BRIGHTNESS:
            self._expect(TokenType.BRIGHTNESS)
            brightness = self._expect_int()
            self._expect(TokenType.PERCENT)
            self._expect(TokenType.SEMI)
            return SetBrightness(set_token, target, brightness)

        raise GlowSyntaxError(
            "expected 'color' or 'brightness'",
            self._current_token.line,
            self._current_token.column,
        )

    def turn_on(self):
        on_token = self._expect(TokenType.ON)
        target = self.target()
        self._expect(TokenType.SEMI)
        return On(on_token, target)

    def turn_off(self):
        off_token = self._expect(TokenType.OFF)
        target = self.target()
        self._expect(TokenType.SEMI)
        return Off(off_token, target)

    def wait_statement(self):
        wait_token = self._expect(TokenType.WAIT)
        num_token = self._expect(TokenType.NUMBER)
        unit_token = self._expect(TokenType.TIME_UNIT)
        self._expect(TokenType.SEMI)
        return Wait(wait_token, TimeLiteral(num_token, unit_token))

    def repeat_statement(self):
        repeat_token = self._expect(TokenType.REPEAT)
        count = self._expect_int()

        self._expect(TokenType.LPAREN)
        nested = self.statement_list(stop_tokens=(TokenType.RPAREN, TokenType.EOF))
        self._expect(TokenType.RPAREN)
        return Repeat(repeat_token, count, nested)

    def program(self) -> Program:
        self._expect(TokenType.LEDS)
        count = self._expect_int()
        self._expect(TokenType.SEMI)

        statements = self.statement_list(stop_tokens=(TokenType.EOF,))
        self._expect(TokenType.EOF)
        return Program(count, statements)

    def parse(self, code: str) -> Node:
        self._tokens = self._tokenize(code)
        self._pos = 0
        self._current_token = self._tokens[0]

        result = self.program()
        if self._current_token.type_ != TokenType.EOF:  # pragma: no cover
            raise self._unexpected_token(self._current_token)
        return result
