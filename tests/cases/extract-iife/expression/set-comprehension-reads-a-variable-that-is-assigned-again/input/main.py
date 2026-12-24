def total(prices, rate):
    rate += 1
    result = sum({price * rate for price in prices})  # [sum({price * rate for price in prices})]
    rate = 0
    return result, rate


assert total([1, 2], 1) == (6, 0)
