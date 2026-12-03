from interpreter.errors import (
    LexicalError,
    PascalError,
    PascalRuntimeError,
    PascalSyntaxError,
)


def test_base_error_format():
    error = PascalError("custom", "message", 2, 3)
    assert str(error) == "message"
    assert error.category == "custom"
    assert error.format("input.pas") == "input.pas:2:3: custom: message"


def test_error_subclasses_categories():
    lexical = LexicalError("bad char", 1, 2)
    syntax = PascalSyntaxError("expected ';'", 3, 4)
    runtime = PascalRuntimeError("division by zero", 5, 6)

    assert lexical.category == "lexical"
    assert syntax.category == "syntax"
    assert runtime.category == "runtime"
    assert lexical.format("a.pas") == "a.pas:1:2: lexical: bad char"
    assert syntax.format("a.pas") == "a.pas:3:4: syntax: expected ';'"
    assert runtime.format("a.pas") == "a.pas:5:6: runtime: division by zero"
