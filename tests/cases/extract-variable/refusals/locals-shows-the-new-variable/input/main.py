def f(a):
    b = a * 2 + 1  # [a * 2]
    return sorted(locals())


assert f(1) == ["a", "b"]
