log = []


def note(value):
    log.append(value)
    return value


def join(*args, **kwargs):
    return args, kwargs


def f(items):
    extracted = note(1)
    return join(*items, last=extracted)


assert f([5]) == ((5,), {"last": 1})
assert log == [1]
