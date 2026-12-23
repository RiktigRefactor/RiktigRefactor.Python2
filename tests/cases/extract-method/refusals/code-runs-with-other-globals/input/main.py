from types import FunctionType


def total(price):
    return price * 2  # [price * 2]


assert FunctionType(total.func_code, {})(1) == 2
