from enum import Enum, auto


class TokenType(Enum):
    # Литералы и служебные символы
    NUMBER = auto()
    LPAREN = auto()
    RPAREN = auto()
    EOF = auto()
    SEMI = auto()
    HEXLITERAL = auto()
    TIME_UNIT = auto()

    PERCENT = auto()

    # Ключевые слова
    LEDS = auto()
    SET = auto()
    ALL = auto()
    COLOR = auto()
    BRIGHTNESS = auto()
    ON = auto()
    OFF = auto()
    WAIT = auto()
    REPEAT = auto()


class Token:
    def __init__(
        self,
        type_: TokenType,
        value: str,
        line: int = 1,
        column: int = 1,
        pos: int = 0,
    ):
        self.type_ = type_
        self.value = value
        self.line = line
        self.column = column
        self.pos = pos

    def __str__(self) -> str:
        return (
            f"Token({self.type_.name}, {self.value!r}, "
            f"line={self.line}, column={self.column}, pos={self.pos})"
        )

    def __repr__(self) -> str:
        return self.__str__()
