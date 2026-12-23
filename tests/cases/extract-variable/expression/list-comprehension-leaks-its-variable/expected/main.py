def f(items):
    x = 0
    extracted = [x for x in items]
    total = sum(extracted)
    return total, x


assert f([1, 2]) == (3, 2)
