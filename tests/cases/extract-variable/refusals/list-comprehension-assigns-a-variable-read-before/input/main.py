def f(x):
    return x, [x for x in (1, 2)]  # [[x for x in (1, 2)]]


assert f(0) == (0, [1, 2])
