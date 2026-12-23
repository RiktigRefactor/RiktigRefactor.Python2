log = []


def note(value):
    log.append(value)
    return value


def make(limit):
    def f():
        return limit - note(1)  # [note(1)]
    return f


assert make(5)() == 4
assert log == [1]
