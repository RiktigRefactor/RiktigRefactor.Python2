def parsed(first, second):
    price = None
    try:
        # [
        price = int(first)
        rate = int(second)
        # ]
    except ValueError:
        return price
    return price, rate


assert parsed("1", "x") == 1
