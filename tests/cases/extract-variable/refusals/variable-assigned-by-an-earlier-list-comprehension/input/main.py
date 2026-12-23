def f(x):
    return [x for x in (1, 2)], x  # [x]#3


assert f(0) == ([1, 2], 2)
