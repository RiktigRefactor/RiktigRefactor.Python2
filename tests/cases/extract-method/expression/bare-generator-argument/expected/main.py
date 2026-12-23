def moved(rate, prices):
    return (price * rate for price in prices)

def total(prices, rate):
    return sum(moved(rate, prices))


assert total([1, 2], 3) == 9
