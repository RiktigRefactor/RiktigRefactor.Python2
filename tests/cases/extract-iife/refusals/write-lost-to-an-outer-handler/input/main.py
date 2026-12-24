def parsed(first, second):
    price = None
    try:
        try:
            # [
            price = int(first)
            rate = int(second)
            # ]
        except ValueError:
            raise KeyError(second)
        return rate
    except KeyError:
        return price


assert parsed("1", "x") == 1
