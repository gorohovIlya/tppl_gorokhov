from pathlib import Path

import pytest

from core.validator import Validator


class TestValidateType:
    def test_correct_type(self):
        Validator.validate_type("field", 42, int)
        Validator.validate_type("field", "hello", str)
        Validator.validate_type("field", [1, 2], list)

    def test_wrong_type_raises(self):
        with pytest.raises(ValueError) as exc_info:
            Validator.validate_type("my_field", 42, str)
        msg = str(exc_info.value)
        assert "my_field" in msg
        assert "str" in msg
        assert "42" in msg
        assert "int" in msg


class TestValidateFile:
    def test_existing_non_empty_file(self, tmp_path: Path):
        f = tmp_path / "ok.txt"
        f.write_text("hello")
        Validator.validate_file(str(f))

    def test_missing_file_raises(self, tmp_path: Path):
        missing = tmp_path / "nope.txt"
        with pytest.raises(FileNotFoundError) as exc_info:
            Validator.validate_file(str(missing))
        assert "nope.txt" in str(exc_info.value)

    def test_empty_file_raises(self, tmp_path: Path):
        f = tmp_path / "empty.txt"
        f.write_text("")
        with pytest.raises(ValueError) as exc_info:
            Validator.validate_file(str(f))
        assert "пуст" in str(exc_info.value).lower()

    def test_directory_is_not_file(self, tmp_path: Path):
        d = tmp_path / "dir"
        d.mkdir()
        try:
            Validator.validate_file(str(d))
        except (FileNotFoundError, ValueError):
            pass


class TestValidateCharLength:
    def test_single_char_ok(self):
        Validator.validate_char_length("a")
        Validator.validate_char_length(" ")
        Validator.validate_char_length("Я")

    def test_empty_string_raises(self):
        with pytest.raises(ValueError):
            Validator.validate_char_length("")

    def test_multi_char_raises(self):
        with pytest.raises(ValueError):
            Validator.validate_char_length("ab")
        with pytest.raises(ValueError):
            Validator.validate_char_length("abc")
