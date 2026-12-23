log = []


def note(value):
    log.append(value)
    return value


def f():
    return note(1) + 1000  # [1000]


assert f() == 1001
assert log == [1]
