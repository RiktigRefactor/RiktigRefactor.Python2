log = []


def note(value):
    log.append(value)
    return value


def f(a):
    return a - note(3)  # [note(3)]


assert f(10) == 7
assert log == [3]
