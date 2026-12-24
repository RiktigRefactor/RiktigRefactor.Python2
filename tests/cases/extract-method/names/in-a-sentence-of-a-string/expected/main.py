def doubled(price):
    return price * 2

def total(price):
    """The price, twice as doubled."""
    return doubled(price)


assert total(1) == 2
