import other


def total(price):
    # double the price
    return price * 2 + other.one()  # [price * 2]


assert total(1) == 3
