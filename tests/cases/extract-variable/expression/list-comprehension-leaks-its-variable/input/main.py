def f(items):
    x = 0
    total = sum([x for x in items])  # [[x for x in items]]
    return total, x


assert f([1, 2]) == (3, 2)
