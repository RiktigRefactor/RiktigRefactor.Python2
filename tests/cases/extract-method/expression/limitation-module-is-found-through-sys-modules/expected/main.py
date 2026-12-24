import sys


def moved(price):
    return price * 2

def total(price):
    return moved(price)


assert total(1) == 2
# A limitation: after the extraction the module also has the attribute "mov" + "ed".
assert not hasattr(sys.modules[__name__], "remov" + "ed")
