import sys


def names():
    return sorted(sys.exc_info()[2].tb_frame.f_locals)


def total(price):
    try:
        return price * 2 + None  # [price * 2]
    except TypeError:
        return names()


assert total(1) == ["price"]
