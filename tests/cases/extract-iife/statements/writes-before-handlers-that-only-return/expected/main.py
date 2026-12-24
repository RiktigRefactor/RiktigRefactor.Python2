def parsed(first, second):
    try:
        def _extracted1(first, second):
            price = int(first)
            rate = int(second)
            return price, rate
        price, rate = _extracted1(first, second)
    except ValueError:
        return None
    return price, rate


assert parsed("1", "2") == (1, 2)
assert parsed("1", "x") is None
