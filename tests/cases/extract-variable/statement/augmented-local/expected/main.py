log = []


def note(value):
    log.append(value)
    return value


def f():
    total = 1
    extracted = note(2)
    total += extracted
    return total


assert f() == 3
assert log == [2]
