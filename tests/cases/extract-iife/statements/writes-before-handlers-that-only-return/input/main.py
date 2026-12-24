def parsed(first, second):
    try:
        # [
        price = int(first)
        rate = int(second)
        # ]
    except ValueError:
        return None
    return price, rate


assert parsed("1", "2") == (1, 2)
assert parsed("1", "x") is None
