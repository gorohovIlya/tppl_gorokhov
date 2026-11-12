from typing import override

from core.validator import Validator


class Token:
    """Класс токена"""

    def __init__(self, token_type: str, token_itself: str, token_position: str) -> None:
        Validator.validate_type("Token.__init__()", token_type, str)
        Validator.validate_type("Token.__init__()", token_itself, str)
        Validator.validate_type("Token.__init__()", token_position, str)
        self.__type = token_type
        self.__itself = token_itself
        self.__position = token_position

    @property
    def type(self) -> str:
        """Возвращает тип токена"""
        return self.__type

    @type.setter
    def type(self, new_token_type: str) -> None:
        """Задаёт тип токена"""
        Validator.validate_type("Token.type()", new_token_type, str)
        self.__type = new_token_type

    @property
    def itself(self) -> str:
        """Возвращает сам токен"""
        return self.__itself

    @itself.setter
    def itself(self, new_itself: str) -> None:
        """Задаёт сам токен"""
        Validator.validate_type("Token.itself()", new_itself, str)
        self.__itself = new_itself

    @property
    def position(self) -> str:
        """Возвращает позицию токена"""
        return self.__position

    @position.setter
    def position(self, new_position: str) -> None:
        """Задаёт позицию токена"""
        Validator.validate_type("Token.position()", new_position, str)
        self.__position = new_position

    def add_char(self, char: str) -> None:
        """Добавляет один символ к телу токена"""
        Validator.validate_char_length(char)
        self.itself += char

    @override
    def __str__(self) -> str:
        """Приводит информацию о токене в строковый формат"""
        return f"({self.type}, {self.itself}, {self.position})"
