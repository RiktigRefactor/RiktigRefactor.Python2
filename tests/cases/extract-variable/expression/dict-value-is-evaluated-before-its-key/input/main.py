log = []


def note(value):
    log.append(value)
    return value


def f():
    return {note("key"): note("value")}  # [note("value")]


assert f() == {"key": "value"}
assert log == ["value", "key"]
