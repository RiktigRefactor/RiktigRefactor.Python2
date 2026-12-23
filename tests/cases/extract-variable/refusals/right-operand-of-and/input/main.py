log = []


def note(value):
    log.append(value)
    return value


def f(a):
    return a and note(1)  # [note(1)]


assert f(0) == 0
assert log == []
