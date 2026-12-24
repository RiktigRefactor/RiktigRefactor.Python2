from order import Order


def total(value):
    return value * 2


def run(order):
    loaded = order.load(3)
    return total(loaded)


order = Order()
assert run(order) == 6
assert order.total == 3
