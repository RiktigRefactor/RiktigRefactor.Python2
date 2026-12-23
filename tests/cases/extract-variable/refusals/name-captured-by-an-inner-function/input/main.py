rate = 3


def f(a):
    show = lambda: rate
    return a * 2 + show()  # [a * 2]


assert f(1) == 5
