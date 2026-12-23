log = []


def note(value):
    log.append(value)
    return value


def f(a):
    return note(1) if a else 0  # [note(1)]


assert f(0) == 0
assert log == []
