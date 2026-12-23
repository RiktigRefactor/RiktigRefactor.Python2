log = []


def note(value):
    log.append(value)
    return value


def f():
    total = 1
    total += note(2)  # [note(2)]
    return total


assert f() == 3
assert log == [2]
