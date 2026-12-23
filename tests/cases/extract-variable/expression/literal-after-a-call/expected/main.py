log = []


def note(value):
    log.append(value)
    return value


def f():
    extracted = 1000
    return note(1) + extracted


assert f() == 1001
assert log == [1]
