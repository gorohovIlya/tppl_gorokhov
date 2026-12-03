import importlib
import runpy
import sys
from pathlib import Path

import pytest

import interpreter.cli as cli_module
from interpreter.cli import main

ROOT = Path(__file__).resolve().parents[1]


def write_program(tmp_path, code: str) -> Path:
    path = tmp_path / "program.pas"
    path.write_text(code, encoding="utf-8")
    return path


def test_cli_file_success(tmp_path, capsys):
    path = write_program(tmp_path, "BEGIN x := 17; y := 11.0 END.")
    assert main([str(path)]) == 0
    out, err = capsys.readouterr()
    assert out == '{"x": 17, "y": 11.0}\n'
    assert err == ""


def test_cli_sorts_keys(tmp_path, capsys):
    path = write_program(tmp_path, "BEGIN z := 1; a := 2 END.")
    assert main([str(path)]) == 0
    out, err = capsys.readouterr()
    assert out == '{"a": 2, "z": 1}\n'
    assert err == ""


def test_cli_empty_program(tmp_path, capsys):
    path = write_program(tmp_path, "BEGIN\nEND.")
    assert main([str(path)]) == 0
    out, err = capsys.readouterr()
    assert out == "{}\n"
    assert err == ""


def test_cli_number_formatting(tmp_path, capsys):
    path = write_program(
        tmp_path,
        "BEGIN a := 1.5; b := 4 / 2; c := 2 END.",
    )
    assert main([str(path)]) == 0
    out, err = capsys.readouterr()
    assert out == '{"a": 1.5, "b": 2.0, "c": 2}\n'
    assert err == ""


def test_cli_syntax_error(tmp_path, capsys):
    path = write_program(
        tmp_path,
        "BEGIN\n    x := 1\n    y := 2\nEND.",
    )
    assert main([str(path)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err == f"{path}:3:5: syntax: expected ';'\n"


def test_cli_lexical_error(tmp_path, capsys):
    path = write_program(tmp_path, "BEGIN\n  x := 1 @ 2\nEND.")
    assert main([str(path)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err == f"{path}:2:10: lexical: invalid character '@'\n"


def test_cli_runtime_errors(tmp_path, capsys):
    path = write_program(
        tmp_path,
        "BEGIN\n    x := y + 1\nEND.",
    )
    assert main([str(path)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err == f"{path}:2:10: runtime: undefined variable 'y'\n"

    path = write_program(
        tmp_path,
        "BEGIN\n    x := 1 / 0\nEND.",
    )
    assert main([str(path)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err == f"{path}:2:12: runtime: division by zero\n"


def test_cli_missing_file(tmp_path, capsys):
    missing = tmp_path / "missing.pas"
    assert main([str(missing)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert str(missing) in err
    assert "cannot read file" in err


def test_cli_unreadable_file(tmp_path, capsys):
    directory = tmp_path / "directory"
    directory.mkdir()
    assert main([str(directory)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "cannot read file" in err


def test_cli_invalid_utf8(tmp_path, capsys):
    path = tmp_path / "bad.pas"
    path.write_bytes(b"\xff")
    assert main([str(path)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "cannot read file" in err


def test_cli_from_string(capsys):
    assert main(["--from-string", "BEGIN x := 1 END."]) == 0
    out, err = capsys.readouterr()
    assert out == '{"x": 1}\n'
    assert err == ""


def test_cli_from_string_short_alias(capsys):
    assert main(["-fs", "BEGIN x := 2 END."]) == 0
    out, err = capsys.readouterr()
    assert out == '{"x": 2}\n'
    assert err == ""


def test_cli_from_string_error(capsys):
    assert main(["--from-string", "BEGIN x := y END."]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err == "<string>:1:12: runtime: undefined variable 'y'\n"


def test_cli_from_file_long_and_short(tmp_path, capsys):
    path = write_program(tmp_path, "BEGIN x := 1 END.")
    assert main(["--from-file", str(path)]) == 0
    out, err = capsys.readouterr()
    assert out == '{"x": 1}\n'
    assert err == ""

    assert main(["-ff", str(path)]) == 0
    out, err = capsys.readouterr()
    assert out == '{"x": 1}\n'
    assert err == ""


def test_cli_usage_errors(tmp_path, capsys):
    path = write_program(tmp_path, "BEGIN END.")

    assert main([]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "file path is required" in err

    assert main([str(path), "--from-string", "BEGIN END."]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "unexpected extra arguments" in err

    assert main([str(path), "--from-file", str(path)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "unexpected extra arguments" in err

    assert main(["--from-string"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "--from-string requires exactly one argument" in err

    assert main(["--from-string", "BEGIN END.", "extra"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "--from-string requires exactly one argument" in err

    assert main(["--from-file"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "--from-file requires exactly one argument" in err

    assert main(["--from-file", str(path), "extra"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "--from-file requires exactly one argument" in err


def test_cli_help_and_unknown_option(capsys):
    assert main(["-h"]) == 0
    out, err = capsys.readouterr()
    assert "usage:" in out
    assert err == ""

    assert main(["--unknown"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "error:" in err


def test_cli_empty_string_source(capsys):
    assert main(["--from-string", ""]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err == "<string>:1:1: syntax: expected 'BEGIN'\n"


def test_cli_serialization_error(monkeypatch, capsys):
    class FakeInterpreter:
        def eval(self, code):
            return {"x": 1 + 2j}

    monkeypatch.setattr(cli_module, "Interpreter", FakeInterpreter)
    assert main(["--from-string", "BEGIN END."]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "<string>: error: cannot serialize result:" in err


def test_main_module_import_does_not_run_program():
    module = importlib.import_module("main")
    assert module.main is cli_module.main


def test_main_entrypoint(monkeypatch, tmp_path, capsys):
    path = write_program(tmp_path, "BEGIN x := 1 END.")
    monkeypatch.setattr(sys, "argv", ["main.py", str(path)])

    with pytest.raises(SystemExit) as exc_info:
        runpy.run_path(str(ROOT / "main.py"), run_name="__main__")

    assert exc_info.value.code == 0
    out, err = capsys.readouterr()
    assert out == '{"x": 1}\n'
    assert err == ""
