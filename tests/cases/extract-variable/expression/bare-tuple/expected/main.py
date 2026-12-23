def f(a, b):
    extracted = b, a
    return extracted


assert f(1, 2) == (2, 1)
