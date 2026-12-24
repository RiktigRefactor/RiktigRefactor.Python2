from rates import *


def total(price):
    return price * rate + multiplied()  # [price * rate]


assert total(1) == 3
