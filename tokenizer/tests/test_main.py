import sys
from pathlib import Path

import pytest

import main as main_module


def run_main(argv, capsys):
    """Запускает main с аргументами, возвращает (код, stdout, stderr)."""
    code = main_module.main(argv)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


class TestMainHelp:
    def test_help_short(self, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main_module.main(["-h"])
        assert exc_info.value.code == 0
        out = capsys.readouterr().out
        assert "usage:" in out
        assert "токенизатор" in out.lower() or "tokenizer" in out.lower()

    def test_help_long(self, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main_module.main(["--help"])
        assert exc_info.value.code == 0
        out = capsys.readouterr().out
        assert "usage:" in out


class TestMainFileInput:
    def test_valid_file(self, tmp_path, capsys):
        f = tmp_path / "code.txt"
        f.write_text("a = 1")
        code, out, err = run_main([str(f)], capsys)
        assert code == 0
        assert "(IDENT, a," in out
        assert "(OP, =," in out
        assert "(INT, 1," in out
        assert err == ""

    def test_missing_file(self, tmp_path, capsys):
        missing = tmp_path / "nope.txt"
        code, out, err = run_main([str(missing)], capsys)
        assert code == 1
        assert "не найден" in err or "not found" in err.lower()

    def test_empty_file(self, tmp_path, capsys):
        f = tmp_path / "empty.txt"
        f.write_text("")
        code, out, err = run_main([str(f)], capsys)
        assert code == 1
        assert "пуст" in err.lower() or "empty" in err.lower()

    def test_file_with_lexical_error(self, tmp_path, capsys):
        f = tmp_path / "bad.txt"
        f.write_text("a @ b")
        code, out, err = run_main([str(f)], capsys)
        assert code == 1
        assert f"{f}:1:3: lexical: unexpected character '@'" in out



class TestMainCodeTextInput:
    def test_short_flag(self, capsys):
        code, out, err = run_main(["-c", "a = 1"], capsys)
        assert code == 0
        assert "(IDENT, a," in out
        assert "(INT, 1," in out

    def test_long_flag(self, capsys):
        code, out, err = run_main(["--code-text", "a + b"], capsys)
        assert code == 0
        assert "(IDENT, a," in out
        assert "(OP, +," in out
        assert "(IDENT, b," in out

    def test_error_reports_input_str(self, capsys):
        code, out, err = run_main(["--code-text", "@"], capsys)
        assert code == 1
        assert "input_str:1:1: lexical: unexpected character '@'" in out


class TestMainArgumentValidation:
    def test_no_arguments(self, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main_module.main([])
        assert exc_info.value.code != 0
        err = capsys.readouterr().err
        assert "usage:" in err

    def test_both_file_and_code_text(self, tmp_path, capsys):
        f = tmp_path / "code.txt"
        f.write_text("a")
        with pytest.raises(SystemExit) as exc_info:
            main_module.main([str(f), "-c", "a"])
        assert exc_info.value.code != 0
        err = capsys.readouterr().err
        assert "not allowed" in err.lower() or "usage:" in err
