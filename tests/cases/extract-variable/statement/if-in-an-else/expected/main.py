log = []


def note(value):
    log.append(value)
    return value


def f(a):
    if a:
        return 1
    else:
        extracted = note(a)
        if extracted:
            return 2
    return 3


assert f(0) == 3
assert log == [0]
