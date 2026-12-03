# Интерпретатор упрощённой версии Pascal

## Установка и запуск

```bash
git clone https://github.com/gorohovIlya/tppl_gorokhov.git
cd tppl_gorokhov/pascal
```


```bash
python main.py --from-string "BEGIN x := 2 + 3 * 4 END."
```

Ожидаемый вывод:

```text
{"x": 14}
```

## Запуск

Основной режим — передать путь к файлу с программой:

```bash
python main.py path/to/program.pas
```

Дополнительно поддерживаются режимы со строкой и с явным указанием файла:

```bash
python main.py --from-string "BEGIN x := 1 END."
python main.py --from-file path/to/program.pas
python main.py -fs "BEGIN x := 1 END."
python main.py -ff path/to/program.pas
```

При успешном выполнении программа печатает в `stdout` одну строку JSON с
переменными корневой области видимости. Ключи отсортированы по возрастанию,
целые значения выводятся без дробной части, вещественные — с `.0` при
необходимости.

Пример:

```bash
$ cat program.pas
BEGIN
  x := 2 + 3 * (2 + 3);
  y := 2 / 2 - 2 + 3 * ((1 + 1) + (1 + 1));
END.

$ python main.py program.pas
{"x": 17, "y": 11.0}
```

Для пустой программы:

```bash
$ python main.py --from-string "BEGIN END."
{}
```

## Расширения

Кроме основного функционала были добавлены:

1. Оператор возведения в степень `^`.
   - Приоритет выше `*` и `/`.
   - Оператор правоассоциативный: `2 ^ 3 ^ 2` равно `2 ^ (3 ^ 2) = 512`.
   - Унарные операторы применяются к фактору: `-2 ^ 2` вычисляется как
     `(-2) ^ 2 = 4`.
2. Режимы запуска `--from-string`/`-fs` и `--from-file`/`-ff`.
   В строковом режиме в сообщениях об ошибках используется имя файла
   `<string>`.

## Тесты

```bash
pytest
```

С отчётом о покрытии:

```bash
pytest --cov=interpreter --cov=main --cov-branch --cov-report=term-missing
```

## Структура проекта

- `main.py` — точка входа;
- `interpreter/token.py` — типы токенов;
- `interpreter/lexer.py` — лексический анализатор;
- `interpreter/nodes.py` — узлы AST;
- `interpreter/parser.py` — рекурсивный спуск;
- `interpreter/interpreter.py` — вычисление AST и области видимости;
- `interpreter/errors.py` — пользовательские ошибки;
- `interpreter/cli.py` — разбор аргументов и вывод результата;
- `tests/` — тесты.
