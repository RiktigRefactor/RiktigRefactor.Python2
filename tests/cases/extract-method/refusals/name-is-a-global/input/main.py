def rate(value):
    return 9


def total(price):
    return price * 2 + rate(1)  # [price * 2]


assert total(1) == 11
