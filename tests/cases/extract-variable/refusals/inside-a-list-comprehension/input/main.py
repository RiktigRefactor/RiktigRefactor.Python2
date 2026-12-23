log = []


def note(value):
    log.append(value)
    return value


def f(a):
    return len([note(1) for _ in range(a)])  # [note(1)]


assert f(0) == 0
assert log == []
