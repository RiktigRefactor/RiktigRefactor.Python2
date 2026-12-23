log = []


def note(value):
    log.append(value)
    return value


def f(a):
    if a:
        b = 1
    return b + note(2)  # [note(2)]


try:
    f(0)
except UnboundLocalError:
    pass
assert log == []
