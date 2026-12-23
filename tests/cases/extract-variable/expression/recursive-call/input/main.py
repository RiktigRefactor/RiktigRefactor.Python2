log = []


def note(value):
    log.append(value)
    return value


def total(items):
    if not items:
        return 0
    return total(note(items[1:])) + items[0]  # [note(items[1:])]


assert total([1, 2]) == 3
assert log == [[2], []]
