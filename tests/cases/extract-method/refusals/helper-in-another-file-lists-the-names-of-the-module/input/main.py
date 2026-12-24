from listing import names


def total(price):
    cost = price * 2  # [price * 2]
    return cost, names()


assert total(1) == (2, ["names", "total"])
