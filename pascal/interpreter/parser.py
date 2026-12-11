from .errors import PascalSyntaxError
from .lexer import Lexer
from .nodes import (
    Assign,
    BinOp,
    Compound,
    Float,
    Int,
    Node,
    NoOp,
    UnaryOp,
    Variable,
)
from .token import Token, TokenType

_TOKEN_DESCRIPTIONS = {
    TokenType.BEGIN: "'BEGIN'",
    TokenType.END: "'END'",
    TokenType.ID: "identifier",
    TokenType.NUMBER: "number",
    TokenType.OPERATOR: "operator",
    TokenType.ASSIGN: "':='",
    TokenType.SEMI: "';'",
    TokenType.LPAREN: "'('",
    TokenType.RPAREN: "')'",
    TokenType.DOT: "'.'",
    TokenType.EOF: "end of file",
    TokenType.MOD: "'MOD'",
    TokenType.PRINT: "'PRINT'",
}


class Parser:
    def __init__(self):
        self._lexer: Lexer = Lexer()
        self._tokens: list[Token] = []
        self._pos: int = 0
        self._current_token: Token = Token(TokenType.EOF, "")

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
            raise PascalSyntaxError(
                f"expected {_TOKEN_DESCRIPTIONS[type_]}",
                token.line,
                token.column,
            )
        self._advance()
        return token

    def _unexpected_token(self, token: Token) -> PascalSyntaxError:
        if token.type_ == TokenType.EOF:
            return PascalSyntaxError(
                "unexpected end of file",
                token.line,
                token.column,
            )
        return PascalSyntaxError(
            f"unexpected token {token.value!r}",
            token.line,
            token.column,
        )

    def variable(self) -> Variable:
        token = self._expect(TokenType.ID)
        return Variable(token)

    def assignment_statement(self) -> Node:
        left = self.variable()
        token = self._expect(TokenType.ASSIGN)
        right = self.expr()
        return Assign(left, token, right)

    def compound_statement(self) -> Node:
        self._expect(TokenType.BEGIN)
        nodes = self.statement_list()
        self._expect(TokenType.END)

        root = Compound()
        root.children.extend(nodes)
        return root

    def statement(self) -> Node:
        token = self._current_token
        if token.type_ == TokenType.BEGIN:
            return self.compound_statement()
        if token.type_ == TokenType.ID:
            return self.assignment_statement()
        if token.type_ in (
            TokenType.SEMI,
            TokenType.END,
            TokenType.DOT,
            TokenType.EOF,
        ):
            return NoOp()
        raise self._unexpected_token(token)

    def statement_list(self) -> list[Node]:
        results = [self.statement()]
        while self._current_token.type_ == TokenType.SEMI:
            self._advance()
            results.append(self.statement())

        if self._current_token.type_ not in (
            TokenType.END,
            TokenType.DOT,
            TokenType.EOF,
        ):
            token = self._current_token
            raise PascalSyntaxError("expected ';'", token.line, token.column)

        return results

    def program(self) -> Node:
        node = self.compound_statement()
        self._expect(TokenType.DOT)
        return node

    def factor(self) -> Node:
        token = self._current_token
        if token.type_ == TokenType.NUMBER:
            self._advance()
            if "." in token.value:
                return Float(token)
            return Int(token)
        if token.type_ == TokenType.OPERATOR and token.value in ("+", "-"):
            self._advance()
            return UnaryOp(token, self.factor())
        if token.type_ == TokenType.LPAREN:
            self._advance()
            result = self.expr()
            self._expect(TokenType.RPAREN)
            return result
        if token.type_ == TokenType.ID:
            return self.variable()
        raise PascalSyntaxError(
            "expected expression",
            token.line,
            token.column,
        )

    def expr(self) -> Node:
        result = self.term()
        while (
            self._current_token.type_ == TokenType.OPERATOR
            and self._current_token.value in ("+", "-")
        ):
            token = self._current_token
            self._advance()
            result = BinOp(result, token, self.term())
        return result

    def power(self) -> Node:
        result = self.factor()
        if (
            self._current_token.type_ == TokenType.OPERATOR
            and self._current_token.value == "^"
        ):
            token = self._current_token
            self._advance()
            result = BinOp(result, token, self.power())
        return result

    def term(self) -> Node:
        result = self.power()
        while (
            self._current_token.type_ == TokenType.OPERATOR
            and self._current_token.value in ("*", "/", "mod")
        ):
            token = self._current_token
            self._advance()
            result = BinOp(result, token, self.power())
        return result

    def parse(self, code: str) -> Node:
        self._tokens = self._tokenize(code)
        self._pos = 0
        self._current_token = self._tokens[0]

        result = self.program()
        if self._current_token.type_ != TokenType.EOF:
            raise self._unexpected_token(self._current_token)
        return result
