log = []


def note(value):
    log.append(value)
    return value


def join(*args, **kwargs):
    return args, kwargs


def f():
    return join(*note([1]), last=note(2))  # [note([1])]


f()
assert log == [2, [1]]
