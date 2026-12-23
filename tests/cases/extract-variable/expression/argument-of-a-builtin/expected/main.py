log = []


def note(value):
    log.append(value)
    return value


def f(items):
    extracted = note(items)
    return len(extracted)


assert f([1, 2]) == 2
assert log == [[1, 2]]
