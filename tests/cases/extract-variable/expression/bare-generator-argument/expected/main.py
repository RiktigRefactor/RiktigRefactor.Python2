def f(items):
    extracted = (x + 1 for x in items)
    return sum(extracted)


assert f([1, 2]) == 5
