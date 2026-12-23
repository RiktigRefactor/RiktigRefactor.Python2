log = []


def note(value):
    log.append(value)
    return value


def f(a):
    extracted = note([1, 2])
    if a in extracted:
        return "in"
    return "out"


assert f(1) == "in"
assert log == [[1, 2]]
