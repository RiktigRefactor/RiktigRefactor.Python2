def totals(prices, rate):
    rate += 1
    result = {price: price * rate for price in prices}  # [price * rate]
    rate = 0
    return result, rate


assert totals([1, 2], 1) == ({1: 2, 2: 4}, 0)
