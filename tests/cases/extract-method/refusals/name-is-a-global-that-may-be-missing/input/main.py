def total(price):
    try:
        extra = surcharge
    except NameError:
        extra = 0
    return price * 2 + extra  # [price * 2]


assert total(1) == 2
