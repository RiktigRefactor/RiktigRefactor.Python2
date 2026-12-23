log = []


def note(value):
    log.append(value)
    return value


def f(a):
    if a in note([1, 2]):  # [note([1, 2])]
        return "in"
    return "out"


assert f(1) == "in"
assert log == [[1, 2]]
