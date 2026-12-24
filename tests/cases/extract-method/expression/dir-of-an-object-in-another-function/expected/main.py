def names(first, second):
    return sorted(dir(first)), second


def moved(price):
    return price * 2

def total(price):
    return moved(price)


assert total(1) == 2
assert "real" in names(1, 2)[0]
