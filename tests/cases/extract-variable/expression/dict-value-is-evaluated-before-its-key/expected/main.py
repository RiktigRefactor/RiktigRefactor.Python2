log = []


def note(value):
    log.append(value)
    return value


def f():
    extracted = note("value")
    return {note("key"): extracted}


assert f() == {"key": "value"}
assert log == ["value", "key"]
