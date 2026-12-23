def f(items):
    return sum(x + 1 for x in items)  # [x + 1 for x in items]


assert f([1, 2]) == 5
