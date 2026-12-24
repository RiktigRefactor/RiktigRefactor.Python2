from rates import *


def total(price):
    return price * rate  # [price * rate]


assert total(1) == 2
