import order


def names(module):
    return [name for name in dir(module) if name[0] != "_"]


assert order.total(1) == 2
assert names(order) == ["total"]
