import other


def double(price):
    return price * 2

def total(price):
    # double the price
    return double(price) + other.one()


assert total(1) == 3
