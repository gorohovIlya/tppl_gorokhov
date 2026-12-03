import json
import sys

from .errors import PascalError
from .interpreter import Interpreter

HELP_TEXT = """usage: main.py [options] <file>

Интерпретатор упрощённой версии языка Pascal.

Режимы запуска:
  main.py <file>                  выполнить программу из файла
  main.py -ff/--from-file <file>  выполнить программу из файла
  main.py -fs/--from-string <code>
                                  выполнить программу, переданную строкой
"""


def _usage_error(message: str) -> int:
    print(f"main.py: error: {message}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if not args:
        return _usage_error("file path is required")

    first = args[0]

    if first in ("-h", "--help"):
        print(HELP_TEXT)
        return 0

    source: str | None = None
    file_path: str | None = None

    if first in ("-fs", "--from-string"):
        if len(args) != 2:
            return _usage_error("--from-string requires exactly one argument")
        source = args[1]
        filename = "<string>"
    elif first in ("-ff", "--from-file"):
        if len(args) != 2:
            return _usage_error("--from-file requires exactly one argument")
        file_path = args[1]
        filename = file_path
    else:
        if first.startswith("-"):
            return _usage_error(f"unknown option {first!r}")
        if len(args) != 1:
            return _usage_error("unexpected extra arguments")
        file_path = first
        filename = file_path

    if source is not None:
        code = source
    else:
        try:
            with open(file_path, "r", encoding="utf-8") as code_file:
                code = code_file.read()
        except (OSError, UnicodeError) as exc:
            print(f"{file_path}: error: cannot read file: {exc}", file=sys.stderr)
            return 1

    try:
        result = Interpreter().eval(code)
    except PascalError as exc:
        print(exc.format(filename), file=sys.stderr)
        return 1

    try:
        output = json.dumps(result, sort_keys=True, allow_nan=False)
    except (TypeError, ValueError) as exc:
        print(f"{filename}: error: cannot serialize result: {exc}", file=sys.stderr)
        return 1

    print(output)
    return 0
