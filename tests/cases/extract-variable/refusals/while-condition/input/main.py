log = []


def note(value):
    log.append(value)
    return value


def f(items):
    while len(note(items)) < 3:  # [note(items)]
        assert len(items) < 3
        items = items + [0]
    return items


assert f([]) == [0, 0, 0]
assert len(log) == 4
