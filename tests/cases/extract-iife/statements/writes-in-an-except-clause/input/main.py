def parsed(text):
    try:
        return int(text)
    except ValueError:
        # [
        price = 0
        rate = len(text)
        # ]
    return price, rate


assert parsed("7") == 7
assert parsed("abc") == (0, 3)
