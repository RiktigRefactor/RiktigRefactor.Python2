def last(price, prices):
    # [
    total = sum([price for price in prices])
    count = len(prices)
    # ]
    return total, count, price


assert last(9, [1, 2]) == (3, 2, 2)
assert last(9, []) == (0, 0, 9)
