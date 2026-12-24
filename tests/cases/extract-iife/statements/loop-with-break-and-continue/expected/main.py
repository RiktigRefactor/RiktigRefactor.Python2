def first_big(prices):
    found = None
    def _extracted1(prices, found):
        for price in prices:
            if price < 2:
                continue
            if price > 2:
                found = price
                break
        return found
    found = _extracted1(prices, found)
    return found


assert first_big([1, 2, 3, 4]) == 3
assert first_big([1]) is None
