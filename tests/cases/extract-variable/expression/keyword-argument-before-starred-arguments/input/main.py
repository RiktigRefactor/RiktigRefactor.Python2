log = []


def note(value):
    log.append(value)
    return value


def join(*args, **kwargs):
    return args, kwargs


def f(items):
    return join(*items, last=note(1))  # [note(1)]


assert f([5]) == ((5,), {"last": 1})
assert log == [1]
