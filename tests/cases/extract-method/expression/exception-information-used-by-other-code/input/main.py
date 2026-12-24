import sys


def total(price, count):
    return price * count + 1  # [price * count]


def problem_with(price):
    try:
        total(price, 3)
    except TypeError:
        return sys.exc_info()[0]


assert total(2, 3) == 7
assert problem_with(None) is TypeError
