import pytest

from src.tokenizer.token_model import Token


class TestTokenInit:
    def test_valid_init(self):
        t = Token("INT", "42", "1:1")
        assert t.type == "INT"
        assert t.itself == "42"
        assert t.position == "1:1"

    def test_invalid_type_raises(self):
        with pytest.raises(ValueError):
            Token(123, "42", "1:1")
        with pytest.raises(ValueError):
            Token("INT", 42, "1:1")
        with pytest.raises(ValueError):
            Token("INT", "42", 11)


class TestTokenProperties:
    def test_type_setter(self):
        t = Token("INT", "42", "1:1")
        t.type = "FLOAT"
        assert t.type == "FLOAT"

    def test_type_setter_invalid(self):
        t = Token("INT", "42", "1:1")
        with pytest.raises(ValueError):
            t.type = 123

    def test_itself_setter(self):
        t = Token("INT", "42", "1:1")
        t.itself = "43"
        assert t.itself == "43"

    def test_itself_setter_invalid(self):
        t = Token("INT", "42", "1:1")
        with pytest.raises(ValueError):
            t.itself = 43

    def test_position_setter(self):
        t = Token("INT", "42", "1:1")
        t.position = "2:5"
        assert t.position == "2:5"

    def test_position_setter_invalid(self):
        t = Token("INT", "42", "1:1")
        with pytest.raises(ValueError):
            t.position = 25


class TestTokenAddChar:
    def test_add_one_char(self):
        t = Token("IDENT", "ab", "1:1")
        t.add_char("c")
        assert t.itself == "abc"

    def test_add_empty_raises(self):
        t = Token("IDENT", "ab", "1:1")
        with pytest.raises(ValueError):
            t.add_char("")

    def test_add_two_chars_raises(self):
        t = Token("IDENT", "ab", "1:1")
        with pytest.raises(ValueError):
            t.add_char("cd")


class TestTokenStr:
    def test_str_format(self):
        t = Token("INT", "42", "1:1")
        assert str(t) == "(INT, 42, 1:1)"

    def test_str_with_quotes(self):
        t = Token("STRING", "hello", "2:3")
        assert str(t) == "(STRING, hello, 2:3)"
