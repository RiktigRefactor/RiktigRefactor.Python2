log = []


def note(value):
    log.append(value)
    return value


def make(limit):
    def f():
        extracted = note(1)
        return limit - extracted
    return f


assert make(5)() == 4
assert log == [1]
