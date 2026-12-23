log = []


def note(value):
    log.append(value)
    return value


def f(a):
    return a and (lambda b=note(1): b)  # [note(1)]


assert f(0) == 0
assert log == []
