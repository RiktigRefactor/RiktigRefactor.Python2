import patches


def price():
    return "old"


def show(value):
    return value


def f():
    return show(patches.apply()), price  # [price]


old = price
assert f()[1] is not old
