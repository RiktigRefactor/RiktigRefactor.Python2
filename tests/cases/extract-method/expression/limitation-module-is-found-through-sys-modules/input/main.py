import sys


def total(price):
    return price * 2  # [price * 2]


assert total(1) == 2
# A limitation: after the extraction the module also has the attribute "mov" + "ed".
assert not hasattr(sys.modules[__name__], "remov" + "ed")
