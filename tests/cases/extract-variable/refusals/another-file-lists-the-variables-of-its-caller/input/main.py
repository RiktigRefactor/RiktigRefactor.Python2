from report import variables_of_caller


def described(price, quantity):
    total = price * quantity  # [price * quantity]
    return total, variables_of_caller()


assert described(2, 3) == (6, ["price", "quantity", "total"])
