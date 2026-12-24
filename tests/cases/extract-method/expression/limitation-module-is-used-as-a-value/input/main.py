import order


def names(module):
    return [name for name in dir(module) if name[0] != "_"]


assert order.total(1) == 2
# A limitation: after the extraction this also lists the new function.
assert "total" in names(order)
