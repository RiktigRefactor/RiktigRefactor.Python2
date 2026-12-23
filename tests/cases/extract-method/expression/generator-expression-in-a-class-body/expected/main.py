def moved(price):
    return price * 2

class Prices(object):
    base = 5
    doubled = list(moved(price) for price in (1, base))


assert Prices.doubled == [2, 10]
