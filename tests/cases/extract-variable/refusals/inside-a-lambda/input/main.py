log = []


def note(value):
    log.append(value)
    return value


def f(a):
    return a or (lambda: note(1))  # [note(1)]


f(0)
assert log == []
