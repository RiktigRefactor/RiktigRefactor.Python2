from order import Order


def total(value):
    return value * 2


def run(order):
    return total(order.load(3))  # [order.load(3)]


order = Order()
assert run(order) == 6
assert order.total == 3
