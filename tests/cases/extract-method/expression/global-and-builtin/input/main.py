RATE = 2


def tax(prices):
    return sum(prices) * RATE  # [sum(prices) * RATE]


assert tax([1, 2]) == 6
RATE = 3
assert tax([1, 2]) == 9
