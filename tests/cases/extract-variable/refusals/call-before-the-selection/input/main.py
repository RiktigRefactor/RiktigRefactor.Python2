log = []


def note(value):
    log.append(value)
    return value


def f():
    return note(1) + note(2)  # [note(2)]


assert f() == 3
assert log == [1, 2]
