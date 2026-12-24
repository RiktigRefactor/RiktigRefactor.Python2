def doubled(prices):
    result = sum([price * 2 for price in prices])  # [[price * 2 for price in prices]]
    price = 1
    return result, price


assert doubled([1, 2]) == (6, 1)
