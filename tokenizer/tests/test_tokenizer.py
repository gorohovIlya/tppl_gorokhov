import pytest

from src.tokenizer.token_model import Token
from src.tokenizer.tokenizer_class import Tokenizer


def types_and_texts(tokens: list[Token]) -> list[tuple[str, str]]:
    return [(t.type, t.itself) for t in tokens]


class TestIsLiteralHelpers:
    def test_is_int_literal(self):
        tok = Tokenizer()
        assert tok.is_int_literal("0")
        assert tok.is_int_literal("123")
        assert not tok.is_int_literal("")
        assert not tok.is_int_literal("12.3")
        assert not tok.is_int_literal("abc")
        assert not tok.is_int_literal("1a")

    def test_is_float_literal(self):
        tok = Tokenizer()
        assert tok.is_float_literal("1.5")
        assert tok.is_float_literal("0.0")
        assert tok.is_float_literal(".5")
        assert tok.is_float_literal("123.456")
        assert not tok.is_float_literal("123")
        assert not tok.is_float_literal(".")
        assert not tok.is_float_literal("123.")
        assert not tok.is_float_literal("1.2.3")
        assert not tok.is_float_literal("a.5")
        assert not tok.is_float_literal(".a")

    def test_is_identifier(self):
        tok = Tokenizer()
        assert tok.is_identifier("abc")
        assert tok.is_identifier("_")
        assert tok.is_identifier("_abc123")
        assert tok.is_identifier("a1_b2")
        assert not tok.is_identifier("")
        assert not tok.is_identifier("1abc")
        assert not tok.is_identifier("a-b")
        assert not tok.is_identifier("a b")

    def test_is_string_literal(self):
        tok = Tokenizer()
        assert tok.is_string_literal("anything") is True


class TestReadHelpers:
    def test_read_digits(self):
        tok = Tokenizer.from_text("123abc")
        assert tok.read(("digits",)) == "123"
        assert tok.src[tok.pos] == "a"

    def test_read_letters(self):
        tok = Tokenizer.from_text("abc123")
        assert tok.read(("letters",)) == "abc"
        assert tok.src[tok.pos] == "1"

    def test_read_letters_and_digits(self):
        tok = Tokenizer.from_text("a1b2c3")
        assert tok.read(("letters", "digits")) == "a1b2c3"

    def test_read_stops_at_unknown(self):
        tok = Tokenizer.from_text("12+34")
        assert tok.read(("digits",)) == "12"
        assert tok.src[tok.pos] == "+"

    def test_read_until_found(self):
        tok = Tokenizer.from_text("abc'def")
        text, closed = tok.read_until("'")
        assert text == "abc"
        assert closed is True
        assert tok.src[tok.pos] == "'"

    def test_read_until_not_found(self):
        tok = Tokenizer.from_text("abcdef")
        text, closed = tok.read_until("'")
        assert text == "abcdef"
        assert closed is False


class TestProperties:
    def test_pos_setter(self):
        tok = Tokenizer()
        tok.pos = 5
        assert tok.pos == 5
        with pytest.raises(ValueError):
            tok.pos = "5"

    def test_line_setter(self):
        tok = Tokenizer()
        tok.line = 3
        assert tok.line == 3
        with pytest.raises(ValueError):
            tok.line = "3"

    def test_col_setter(self):
        tok = Tokenizer()
        tok.col = 7
        assert tok.col == 7
        with pytest.raises(ValueError):
            tok.col = "7"

    def test_src_setter(self):
        tok = Tokenizer()
        tok.src = "abc"
        assert tok.src == "abc"
        with pytest.raises(ValueError):
            tok.src = 123


class TestFactories:
    def test_from_text(self):
        tok = Tokenizer.from_text("abc")
        assert tok.src == "abc"

    def test_from_file(self, tmp_path):
        f = tmp_path / "code.txt"
        f.write_text("abc\n")
        tok = Tokenizer.from_file(str(f))
        assert tok.src == "abc\n"

    def test_from_file_missing(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            _ = Tokenizer.from_file(str(tmp_path / "nope.txt"))

    def test_from_file_empty(self, tmp_path):
        f = tmp_path / "empty.txt"
        f.write_text("")
        with pytest.raises(ValueError):
            _ = Tokenizer.from_file(str(f))


class TestTokenizeSimple:
    def test_empty_source(self):
        tok = Tokenizer.from_text("")
        assert tok.tokenize() == []

    def test_only_whitespace(self):
        tok = Tokenizer.from_text("   \t\r\n  \n")
        assert tok.tokenize() == []

    def test_single_int(self):
        tok = Tokenizer.from_text("42")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("INT", "42")]
        assert tokens[0].position == "1:1"

    def test_single_float(self):
        tok = Tokenizer.from_text("3.14")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("FLOAT", "3.14")]

    def test_float_leading_dot(self):
        tok = Tokenizer.from_text(".5")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("FLOAT", ".5")]

    def test_int_then_dot_not_float(self):
        tok = Tokenizer.from_text("5.")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("INT", "5")]
        assert any("unexpected character '.'" in e for e in tok.errors)

    def test_single_ident(self):
        tok = Tokenizer.from_text("abc")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("IDENT", "abc")]

    def test_ident_with_underscore_and_digits(self):
        tok = Tokenizer.from_text("_a1_b2")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("IDENT", "_a1_b2")]

    def test_keyword(self):
        tok = Tokenizer.from_text("if")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("KEYWORD", "if")]

    def test_keyword_vs_ident(self):
        tok = Tokenizer.from_text("if ifx xif")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [
            ("KEYWORD", "if"),
            ("IDENT", "ifx"),
            ("IDENT", "xif"),
        ]

    def test_string(self):
        tok = Tokenizer.from_text('"hello world"')
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("STRING", "hello world")]

    def test_empty_string(self):
        tok = Tokenizer.from_text('""')
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("STRING", "")]

    def test_unterminated_string(self):
        tok = Tokenizer.from_text('"abc')
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("STRING", "abc")]
        assert any("unterminated string" in e for e in tok.errors)

    def test_single_char_ops(self):
        tok = Tokenizer.from_text("+ - * / = < >")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [
            ("OP", "+"),
            ("OP", "-"),
            ("OP", "*"),
            ("OP", "/"),
            ("OP", "="),
            ("OP", "<"),
            ("OP", ">"),
        ]

    def test_two_char_ops(self):
        tok = Tokenizer.from_text("== <= >=")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [
            ("OP", "=="),
            ("OP", "<="),
            ("OP", ">="),
        ]

    def test_two_char_ops_greedy(self):
        tok = Tokenizer.from_text("==")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("OP", "==")]

    def test_separators(self):
        tok = Tokenizer.from_text("{ } ( ) ; ,")
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [
            ("SEP", "{"),
            ("SEP", "}"),
            ("SEP", "("),
            ("SEP", ")"),
            ("SEP", ";"),
            ("SEP", ","),
        ]

    def test_unexpected_char(self):
        tok = Tokenizer.from_text("@")
        tokens = tok.tokenize()
        assert tokens == []
        assert any("unexpected character '@'" in e for e in tok.errors)
        assert tok.errors[0].startswith("input_str:1:1: lexical:")

    def test_error_position(self):
        tok = Tokenizer.from_text("a @ b")
        _ = tok.tokenize()
        assert "input_str:1:3: lexical: unexpected character '@'" in tok.errors


class TestTokenizeComplex:
    def test_full_program(self):
        src = (
            "def add(a, b):\n"
            "    return a + b\n"
            "\n"
            "x = add(1, 2.5)\n"
            "# комментарий\n"
            'print("result")\n'
        )
        tok = Tokenizer.from_text(src)
        tokens = tok.tokenize()
        assert tok.errors == []
        assert types_and_texts(tokens) == [
            ("KEYWORD", "def"),
            ("IDENT", "add"),
            ("SEP", "("),
            ("IDENT", "a"),
            ("SEP", ","),
            ("IDENT", "b"),
            ("SEP", ")"),
            ("KEYWORD", "return"),
            ("IDENT", "a"),
            ("OP", "+"),
            ("IDENT", "b"),
            ("IDENT", "x"),
            ("OP", "="),
            ("IDENT", "add"),
            ("SEP", "("),
            ("INT", "1"),
            ("SEP", ","),
            ("FLOAT", "2.5"),
            ("SEP", ")"),
            ("IDENT", "print"),
            ("SEP", "("),
            ("STRING", "result"),
            ("SEP", ")"),
        ]

    def test_positions_multiline(self):
        src = "a\nbb\n  c"
        tok = Tokenizer.from_text(src)
        tokens = tok.tokenize()
        assert [(t.itself, t.position) for t in tokens] == [
            ("a", "1:1"),
            ("bb", "2:1"),
            ("c", "3:3"),
        ]

    def test_comment_skipped(self):
        src = "a # this is a comment\nb"
        tok = Tokenizer.from_text(src)
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("IDENT", "a"), ("IDENT", "b")]
        assert tok.errors == []

    def test_comment_at_eof_without_newline(self):
        src = "a # comment"
        tok = Tokenizer.from_text(src)
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("IDENT", "a")]
        assert tok.errors == []

    def test_crlf_line_endings(self):
        src = "a\r\nb"
        tok = Tokenizer.from_text(src)
        tokens = tok.tokenize()
        assert types_and_texts(tokens) == [("IDENT", "a"), ("IDENT", "b")]

    def test_multiple_errors(self):
        tok = Tokenizer.from_text("@ @")
        _ = tok.tokenize()
        assert len(tok.errors) == 2
        assert "1:1" in tok.errors[0]
        assert "1:3" in tok.errors[1]
