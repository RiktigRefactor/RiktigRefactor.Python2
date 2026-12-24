from types import FunctionType


def total(price):
    return price * 2  # [price * 2]


# A limitation: after the extraction, calling this copy fails, since its globals have no new function.
copy = FunctionType(total.func_code, {})
assert copy.func_name == "total"
assert total(1) == 2
