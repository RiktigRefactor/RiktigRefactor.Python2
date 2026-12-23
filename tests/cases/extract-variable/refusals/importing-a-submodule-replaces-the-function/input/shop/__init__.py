def price(value):
    return "old"


def load():
    __import__("shop.price")


def f():
    return price(load())  # [load()]
