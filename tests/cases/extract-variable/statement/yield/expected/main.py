log = []


def note(value):
    log.append(value)
    return value


def f(a):
    extracted = note(a)
    b = yield extracted
    yield b


assert f(1).next() == 1
assert log == [1]
