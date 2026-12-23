log = []


def note(value):
    log.append(value)
    return value


def f():
    assert note(1)  # [note(1)]


f()
assert log == [1]
