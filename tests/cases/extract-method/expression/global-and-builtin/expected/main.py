RATE = 2


def moved(prices):
    return sum(prices) * RATE

def tax(prices):
    return moved(prices)


assert tax([1, 2]) == 6
RATE = 3
assert tax([1, 2]) == 9
