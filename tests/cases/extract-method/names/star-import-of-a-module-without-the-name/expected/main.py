from rates import *


def multiplied(price):
    return price * rate

def total(price):
    return multiplied(price)


assert total(1) == 2
