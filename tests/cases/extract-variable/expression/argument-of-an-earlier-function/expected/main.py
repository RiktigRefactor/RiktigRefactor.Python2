log = []


def note(value):
    log.append(value)
    return value


def describe(value):
    return "<%s>" % value


def f():
    extracted = note(1)
    return describe(extracted)


assert f() == "<1>"
assert log == [1]
