# reliable-program

Программа для сбора показаний с двух сетевых датчиков по TCP и сохранения их в CSV.

- Порт **5123** — температура и давление (`temp_pressure.csv`, колонки `timestamp_us,temperature,pressure`).
- Порт **5124** — показания акселерометра (`accel.csv`, колонки `timestamp_us,x,y,z`).

Для каждого порта запускается по 4 потоков подключений (итого 8 потоков), отдельный поток записи в CSV выполняет дедупликацию строк. Подключения идут к хостам `95.163.237.76` и `84.237.21.36` с переключением на запасной хост и повторным подключением при ошибке. CSV-файлы создаются в текущей рабочей директории.

## Требования

- Python **3.13 или новее** (указан в `.python-version` и `pyproject.toml`).
- [uv](https://docs.astral.sh/uv/) — рекомендуемый способ управления окружением (или обычный `venv` + `pip`).

## Скачивание

```bash
git clone https://github.com/gorohovIlya/tppl_gorokhov.git
cd tppl_gorokhov/reliable_program
```

```bash
cd reliable_program
```


```bash
uv sync
```


```bash
python3 -m venv .venv
.venv/bin/pip install pytest
```

## Запуск

Сбор данных в течение 60 секунд (значение по умолчанию):

```bash
uv run python main.py
```

Сбор в течение заданного числа секунд:

```bash
uv run python main.py --duration 30
```

С активированным окружением можно запускать напрямую:

```bash
source .venv/bin/activate
python main.py --duration 60
```

Остановить сбор досрочно можно клавишами `Ctrl+C`: программа корректно завершит потоки, сбросит буферы и выведет статистику по каждому потоку данных:

```
server1: received=..., valid=..., saved=...
server2: received=..., valid=..., saved=...
```

## Тестирование

```bash
uv run pytest -q
```


```bash
uv run pytest -v
uv run pytest tests/test_request.py
```

```bash
.venv/bin/pytest -q
```

## Структура проекта

```text
main.py                  # точка входа
src/cli.py               # аргументы командной строки, запуск потоков, запись CSV
src/request.py           # TCP-протокол, handshake, приём пакетов, переподключение
src/stats.py             # потокобезопасные счётчики received/valid/saved
tests/conftest.py        # фиктивный TCP-сервер и фабрики пакетов
tests/test_*.py          # тесты CLI, сетевого слоя и статистики
```
