class Prices(object):
    base = 5
    doubled = list(price * 2 for price in (1, base))  # [price * 2]


assert Prices.doubled == [2, 10]
