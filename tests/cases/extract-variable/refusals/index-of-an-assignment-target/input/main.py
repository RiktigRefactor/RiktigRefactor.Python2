log = []


def note(value):
    log.append(value)
    return value


def f(items):
    items[note(0)] = note(1)  # [note(0)]


f([5])
assert log == [1, 0]
