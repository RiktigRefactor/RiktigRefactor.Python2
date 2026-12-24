def names(first, second):
    return sorted(dir(first)), second


def total(price):
    return price * 2  # [price * 2]


assert total(1) == 2
assert "real" in names(1, 2)[0]
