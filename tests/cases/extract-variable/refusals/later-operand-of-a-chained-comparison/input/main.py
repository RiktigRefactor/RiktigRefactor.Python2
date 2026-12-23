log = []


def note(value):
    log.append(value)
    return value


def f(a):
    return 1 < a < note(1)  # [note(1)]


assert f(0) == 0
assert log == []
