log = []


def note(value):
    log.append(value)
    return value


def f(items):
    total = 0
    extracted = note(items)
    for item in extracted:
        total += item
    return total


assert f([1, 2]) == 3
assert log == [[1, 2]]
