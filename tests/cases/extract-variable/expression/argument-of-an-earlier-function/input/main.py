log = []


def note(value):
    log.append(value)
    return value


def describe(value):
    return "<%s>" % value


def f():
    return describe(note(1))  # [note(1)]


assert f() == "<1>"
assert log == [1]
