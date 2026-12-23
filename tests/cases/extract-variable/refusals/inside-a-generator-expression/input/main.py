log = []


def note(value):
    log.append(value)
    return value


def f(a):
    return a or (note(1) for _ in 'x')  # [note(1)]


f(0)
assert log == []
