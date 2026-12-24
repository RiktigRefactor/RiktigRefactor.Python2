import sys


def caller_value(name):
    return sys._getframe(1).f_locals[name]


def total(price, rate):
    price = price + 1
    return (lambda price, rate: price * rate)(price, rate), caller_value("price")


assert total(1, 2) == (4, 2)
