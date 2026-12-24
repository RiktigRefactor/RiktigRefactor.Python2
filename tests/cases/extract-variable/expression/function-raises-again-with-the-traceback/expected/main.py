import sys


def total(price, count):
    try:
        subtotal = price * count
        return subtotal + 1
    except TypeError:
        kind, value, traceback = sys.exc_info()
        raise ValueError, "no price", traceback


def problem_with(price):
    try:
        total(price, 3)
    except ValueError:
        return sys.exc_info()[1].args


assert total(2, 3) == 7
assert problem_with(None) == ("no price",)
