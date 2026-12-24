def doubled(prices):
    result = sum((lambda prices: [price * 2 for price in prices])(prices))
    price = 1
    return result, price


assert doubled([1, 2]) == (6, 1)
