log = []


def note(value):
    log.append(value)
    return value


def total(items):
    if not items:
        return 0
    extracted = note(items[1:])
    return total(extracted) + items[0]


assert total([1, 2]) == 3
assert log == [[2], []]
