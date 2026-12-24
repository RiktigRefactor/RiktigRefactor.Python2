from types import FunctionType


def moved(price):
    return price * 2

def total(price):
    return moved(price)


# A limitation: after the extraction, calling this copy fails, since its globals have no new function.
copy = FunctionType(total.func_code, {})
assert copy.func_name == "total"
assert total(1) == 2
