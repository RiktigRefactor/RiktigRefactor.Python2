def moved(price):
    price += 1
    total = price * 2
    return price, total

def orders(prices, log):
    try:
        for price in prices:
            price, total = moved(price)
            yield total
    finally:
        log.append("closed")


log = []
assert list(orders([1, 2], log)) == [4, 6]
assert log == ["closed"]
