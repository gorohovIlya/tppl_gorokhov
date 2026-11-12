import sys
from pathlib import Path

from src.tokenizer.tokenizer_class import Tokenizer


USAGE = "usage: tokenizer [-h] [-c CODE] [file]"

HELP = f"""{USAGE}

Токенизатор исходного кода. Превращает текст программы в последовательность токенов.

positional arguments:
  file                  Путь к файлу с исходным кодом для токенизации.

options:
  -h, --help            показать эту справку и выйти
  -c, --code-text CODE  Строка с исходным кодом для токенизации (вместо файла).

Примеры использования:
  python main.py input.txt
  python main.py --code-text "a = 1 + 2"
  python main.py -c "if x >= 5: print('hi')"
"""


def print_tokens(tokens) -> None:
    """Печатает токены в формате (TYPE, text, line:col)."""
    for token in tokens:
        print(token)


def parse_args(argv: list[str]) -> tuple[str | None, str | None]:
    """Разбирает аргументы командной строки без сторонних библиотек."""
    file_path = None
    code_text = None
    index = 0

    while index < len(argv):
        arg = argv[index]

        if arg in ("-h", "--help"):
            print(HELP)
            raise SystemExit(0)

        if arg in ("-c", "--code-text"):
            if index + 1 >= len(argv):
                print(f"error: {arg} требует значение", file=sys.stderr)
                print(USAGE, file=sys.stderr)
                raise SystemExit(2)
            code_text = argv[index + 1]
            index += 2
        elif arg.startswith("-") and arg != "-":
            print(f"error: неизвестный аргумент '{arg}'", file=sys.stderr)
            print(USAGE, file=sys.stderr)
            raise SystemExit(2)
        else:
            if file_path is not None:
                print("error: указано больше одного файла", file=sys.stderr)
                print(USAGE, file=sys.stderr)
                raise SystemExit(2)
            file_path = arg
            index += 1

    if file_path is not None and code_text is not None:
        print(
            "error: file and --code-text are not allowed together",
            file=sys.stderr,
        )
        print(USAGE, file=sys.stderr)
        raise SystemExit(2)

    if file_path is None and code_text is None:
        print(USAGE, file=sys.stderr)
        raise SystemExit(2)

    return file_path, code_text


def main(argv: list[str] | None = None) -> int:
    file_path, code_text = parse_args(sys.argv[1:] if argv is None else argv)

    try:
        if code_text is not None:
            tokenizer = Tokenizer.from_text(code_text)
        else:
            if not Path(file_path).is_file():
                print(f"error: файл '{file_path}' не найден", file=sys.stderr)
                return 1
            tokenizer = Tokenizer.from_file(file_path)
    except (FileNotFoundError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    tokens = tokenizer.tokenize()
    print_tokens(tokens)

    if tokenizer.errors:
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
