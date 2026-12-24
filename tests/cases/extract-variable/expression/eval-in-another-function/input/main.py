def rate(formula):
    return eval(formula)


def total(price):
    return price * 2 + rate("1 + 1")  # [price * 2]


assert total(1) == 4
