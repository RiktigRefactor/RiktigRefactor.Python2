def totals(prices, rate):
    rate += 1
    result = {price: (lambda price, rate: price * rate)(price, rate) for price in prices}
    rate = 0
    return result, rate


assert totals([1, 2], 1) == ({1: 2, 2: 4}, 0)
