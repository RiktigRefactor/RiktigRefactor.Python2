log = []


def note(value):
    log.append(value)
    return value


def f():
    return {note("key"): note("value")}  # [note("key")]


f()
assert log == ["value", "key"]
