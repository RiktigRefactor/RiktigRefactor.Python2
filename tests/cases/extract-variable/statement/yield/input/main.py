log = []


def note(value):
    log.append(value)
    return value


def f(a):
    b = yield note(a)  # [note(a)]
    yield b


assert f(1).next() == 1
assert log == [1]
