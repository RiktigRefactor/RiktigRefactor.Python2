import sys


def total(price):
    names = [name for name in dir(sys.modules[__name__]) if name[0] != "_"]
    return price * 2, names  # [price * 2]


assert total(1) == (2, ["sys", "total"])
