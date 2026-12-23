log = []


def note(value):
    log.append(value)
    return value


def f(a):
    extracted = note(3)
    return a - extracted


assert f(10) == 7
assert log == [3]
