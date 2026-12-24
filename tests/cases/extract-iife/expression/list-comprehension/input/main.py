def doubled(prices, rate):
    big = [price for price in prices if price > 1]
    return [price * rate for price in big], big  # [[price * rate for price in big]]


assert doubled([1, 2, 3], 2) == ([4, 6], [2, 3])
