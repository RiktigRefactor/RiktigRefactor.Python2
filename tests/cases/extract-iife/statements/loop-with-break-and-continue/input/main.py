def first_big(prices):
    found = None
    # [
    for price in prices:
        if price < 2:
            continue
        if price > 2:
            found = price
            break
    # ]
    return found


assert first_big([1, 2, 3, 4]) == 3
assert first_big([1]) is None
