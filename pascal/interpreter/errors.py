class PascalError(Exception):
    """Base class for all user-facing interpreter errors."""

    def __init__(self, category: str, message: str, line: int, column: int):
        super().__init__(message)
        self.category = category
        self.message = message
        self.line = line
        self.column = column

    def format(self, filename: str) -> str:
        return f"{filename}:{self.line}:{self.column}: {self.category}: {self.message}"


class LexicalError(PascalError):
    def __init__(self, message: str, line: int, column: int):
        super().__init__("lexical", message, line, column)


class PascalSyntaxError(PascalError):
    def __init__(self, message: str, line: int, column: int):
        super().__init__("syntax", message, line, column)


class PascalRuntimeError(PascalError):
    def __init__(self, message: str, line: int, column: int):
        super().__init__("runtime", message, line, column)
