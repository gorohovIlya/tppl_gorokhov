from typing import Self

from core.validator import Validator

from .token_model import Token


class Tokenizer:
    """
    Класс, реализующий токенизатор. Превращает исходный код в последовательность токенов
    """

    def __nextline(self) -> None:
        """Переходит к следующей строке"""
        self.line += 1
        self.col = 1
        self.pos += 1

    def __advance(self) -> None:
        """Пропускает символ"""
        self.pos += 1

    def __safe_get_from_for_read(self, key: str) -> str | None:
        """Позволяет безопасно взять значение из словаря self.__for_read"""
        if key in self.__for_read:
            return self.__for_read[key]
        else:
            return None

    def __safe_get_from_mapping(self, key: str) -> str | None:
        """Позволяет безопасно взять значение из словаря self.__mapping"""
        if key in self.__mapping:
            return self.__mapping[key]
        else:
            return None

    def read(self, key: tuple) -> str:
        """
        Читает символы, пока они входят в наборы, указанные в key.
        """
        result = []
        while self.pos < len(self.src):
            c = self.src[self.pos]
            is_valid = False
            for k in key:
                chars = self.__safe_get_from_for_read(k)
                if chars and c.lower() in chars:
                    is_valid = True
                    break

            if is_valid:
                result.append(c)
                self.__advance()
                self.col += 1
            else:
                break
        return "".join(result)

    def read_until(self, char: str) -> tuple[str, bool]:
        """
        Читает символы до указанного char (не включая его).
        Возвращает (прочитанная_строка, найден_ли_разделитель).
        """
        result = []
        while self.pos < len(self.src):
            current_char = self.src[self.pos]

            if current_char == char:
                return "".join(result), True

            result.append(current_char)
            self.__advance()
            self.col += 1

        return "".join(result), False

    def is_int_literal(self, seq: str) -> bool:
        """Проверяет, является ли строка целым числом (только цифры)"""
        return seq.isdigit()

    def is_float_literal(self, seq: str) -> bool:
        """
        Проверяет, является ли строка числом с плавающей точкой.
        Валидные варианты: '123.45', '.5', '0.5'
        """
        if seq.count(".") != 1:
            return False
        int_part, mantissa = seq.split(".")
        return (
            (int_part.isdigit() or int_part == "")
            and mantissa.isdigit()
            and mantissa != ""
        )

    def is_string_literal(self, seq: str) -> bool:
        return True

    def is_identifier(self, seq: str) -> bool:
        if not seq:
            return False
        first = seq[0]
        if not (first.isalpha() or first == "_"):
            return False
        return all(c.isalnum() or c == "_" for c in seq)

    def __add_error(self, line: int, col: int, error_msg: str) -> None:
        """Добавляет ошибку в формате <файл>:<строка>:<столбец>: lexical: <сообщение>"""
        full_msg = f"{self.__file_name}:{line}:{col}: lexical: {error_msg}"
        self.__errors.append(full_msg)

    def __add_token(self, token: Token) -> None:
        self.__tokens.append(token)

    def __process(self) -> None:
        """Основной цикл токенизации"""
        while self.pos < len(self.src):
            c = self.src[self.pos]

            # 1. Пропуск пробельных символов
            if c in " \t\r":
                self.__advance()
                self.col += 1
                continue

            # 2. Комментарии
            if c == "#":
                self.read_until("\n")
                continue

            # 3. Перевод строки
            if c == "\n":
                self.__nextline()
                continue

            start_line, start_col = self.line, self.col
            position_str = f"{start_line}:{start_col}"

            # 4. Числа (INT / FLOAT)
            if c.isdigit() or (
                c == "."
                and self.pos + 1 < len(self.src)
                and self.src[self.pos + 1].isdigit()
            ):
                if c == ".":
                    self.__advance()
                    self.col += 1
                    text = "." + self.read(("digits",))
                else:
                    text = self.read(("digits",))
                    if (
                        self.pos + 1 < len(self.src)
                        and self.src[self.pos] == "."
                        and self.src[self.pos + 1].isdigit()
                    ):
                        self.__advance()
                        self.col += 1
                        text += "." + self.read(("digits",))

                if self.is_float_literal(text):
                    kind = "FLOAT"
                elif self.is_int_literal(text):
                    kind = "INT"
                else:
                    self.__add_error(
                        start_line, start_col, f"invalid numeric literal '{text}'"
                    )
                    kind = "ERROR"

                token = Token(kind, text, position_str)
                self.__add_token(token)
                continue

            elif c.isalpha() or c == "_":
                text = self.read(("letters", "digits", "_"))
                kind = self.__safe_get_from_mapping(text)
                if kind is None:
                    kind = "IDENT"

                token = Token(kind, text, position_str)
                self.__add_token(token)
                continue

            # 6. Строки (STRING)
            elif c == '"':
                self.__advance()
                self.col += 1

                text, closed = self.read_until('"')

                if closed:
                    self.__advance()
                    self.col += 1
                else:
                    self.__add_error(start_line, start_col, "unterminated string")

                token = Token("STRING", text, position_str)
                self.__add_token(token)
                continue

            elif c == ":":
                self.__advance()
                self.col += 1
                continue

            # 8. Операторы
            two_chars = self.src[self.pos : self.pos + 2]
            kind_two = self.__safe_get_from_mapping(two_chars)

            if kind_two is not None:
                text = two_chars
                self.__advance()
                self.__advance()
                self.col += 2
                token = Token(kind_two, text, position_str)
                self.__add_token(token)
                continue

            kind_one = self.__safe_get_from_mapping(c)

            if kind_one is not None:
                token = Token(kind_one, c, position_str)
                self.__add_token(token)
                self.__advance()
                self.col += 1
                continue

            self.__add_error(start_line, start_col, f"unexpected character '{c}'")
            self.__advance()
            self.col += 1

    def __init__(self):
        self.__pos: int = 0
        self.__line: int = 1
        self.__col: int = 1
        self.__src: str = ""
        self.__file_name: str = "input_str"
        self.__mapping: dict[str, str] = {
            "if": "KEYWORD",
            "else": "KEYWORD",
            "while": "KEYWORD",
            "return": "KEYWORD",
            "for": "KEYWORD",
            "def": "KEYWORD",
            "+": "OP",
            "-": "OP",
            "*": "OP",
            "/": "OP",
            "=": "OP",
            "<": "OP",
            ">": "OP",
            "==": "OP",
            "<=": "OP",
            ">=": "OP",
            "{": "SEP",
            "}": "SEP",
            "(": "SEP",
            ")": "SEP",
            ";": "SEP",
            ",": "SEP",
        }
        self.__for_read: dict[str, str] = {
            "digits": "0123456789",
            "letters": "abcdefghijklmnopqrstuvwxyz",
            "_": "_",
        }

        self.__tokens: list[Token,] = []
        self.__errors: list[str] = []

    @property
    def errors(self) -> list[str]:
        """Возвращает список ошибок после токенизации."""
        return list(self.__errors)

    @property
    def pos(self) -> int:
        """Возвращает текущую позицию токенизатора"""
        return self.__pos

    @pos.setter
    def pos(self, new_pos: int) -> None:
        """Задаёт позицию токенизатора"""
        Validator.validate_type("Tokenizer.pos()", new_pos, int)
        self.__pos = new_pos

    @property
    def line(self) -> int:
        """Возвращает текущую строку токенизатора"""
        return self.__line

    @line.setter
    def line(self, new_line: int) -> None:
        """Задаёт строку токенизатора"""
        Validator.validate_type("Tokenizer.line()", new_line, int)
        self.__line = new_line

    @property
    def col(self) -> int:
        """Возвращает текущий столбец токенизатора"""
        return self.__col

    @col.setter
    def col(self, new_col: int) -> None:
        """Задаёт столбец токенизатора"""
        Validator.validate_type("Tokenizer.col()", new_col, int)
        self.__col = new_col

    @property
    def src(self) -> str:
        """Возвращает код, который нужно обработать"""
        return self.__src

    @src.setter
    def src(self, new_src: str) -> None:
        """Задаёт код, который нужно обработать"""
        Validator.validate_type("Tokenizer.src()", new_src, str)
        self.__src = new_src

    def tokenize(self) -> list[Token]:
        self.__tokens = []
        self.__errors = []
        self.__pos = 0
        self.__line = 1
        self.__col = 1

        self.__process()

        if self.__errors:
            for err in self.__errors:
                print(err)

        return self.__tokens

    @classmethod
    def from_text(cls, text_source: str) -> Self:
        """Создать объект токенизатора на основе текста с кодом"""
        tokenizer = cls()
        tokenizer.src = text_source
        return tokenizer

    @classmethod
    def from_file(cls, file_path: str) -> Self:
        Validator.validate_file(file_path)
        tokenizer = cls()
        tokenizer.__file_name = file_path
        with open(file_path, "r") as file:
            src = file.read()
        tokenizer.src = src
        return tokenizer
