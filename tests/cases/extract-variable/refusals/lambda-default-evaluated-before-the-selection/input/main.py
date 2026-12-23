log = []


def note(value):
    log.append(value)
    return value


def f():
    return (lambda a=note(1): a), note(2)  # [note(2)]


f()
assert log == [1, 2]
