from pathlib import Path
from typing import Any


class Validator:
    """Класс валидатора для проверки значений перед записью"""

    @staticmethod
    def validate_type(field_or_function: str, value: Any, expected_type: type) -> None:
        if type(value) is not expected_type:
            raise ValueError(
                f"{field_or_function} ожидает значение типа {expected_type}. Передано: {value}, тип: {type(value)}"
            )

    @staticmethod
    def validate_file(file_path: str):
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Файл `{file_path}` не существует")
        elif path.stat().st_size == 0:
            raise ValueError(f"Файл `{file_path}` пуст")

    @staticmethod
    def validate_char_length(char: str) -> None:
        if len(char) != 1:
            raise ValueError("К токену можно добавить не более одного символа за раз")
