log = []


def note(value):
    log.append(value)
    return value


def f(items):
    return len(note(items))  # [note(items)]


assert f([1, 2]) == 2
assert log == [[1, 2]]
