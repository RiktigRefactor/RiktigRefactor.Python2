log = []


def note(value):
    log.append(value)
    return value


def f():
    note(1); return note(2)  # [note(2)]


assert f() == 2
assert log == [1, 2]
