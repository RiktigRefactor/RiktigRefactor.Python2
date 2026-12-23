log = []


def note(value):
    log.append(value)
    return value


def f():
    return describe(note(1))  # [note(1)]


try:
    f()
except NameError:
    pass
assert log == []


def describe(value):
    return value
