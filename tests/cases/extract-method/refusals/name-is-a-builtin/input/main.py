def total(prices):
    return sum(prices) + prices[0] * 2  # [prices[0] * 2]


assert total([1, 2]) == 5
