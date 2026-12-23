import sys


def total(price):
    return price * 2  # [price * 2]


assert total(1) == 2
assert not hasattr(sys.modules[__name__], "mov" + "ed")
