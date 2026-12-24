def rate(formula):
    return eval(formula)


def total(price):
    tax = price * 2
    return tax + rate("1 + 1")


assert total(1) == 4
