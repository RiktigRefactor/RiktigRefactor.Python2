import __builtin__


def replace():
    __builtin__.abs = lambda value: "new"
    return -1


def f():
    return abs(replace())  # [replace()]


assert f() == 1
