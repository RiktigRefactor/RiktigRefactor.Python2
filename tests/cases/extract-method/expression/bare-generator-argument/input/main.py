def total(prices, rate):
    return sum(price * rate for price in prices)  # [price * rate for price in prices]


assert total([1, 2], 3) == 9
