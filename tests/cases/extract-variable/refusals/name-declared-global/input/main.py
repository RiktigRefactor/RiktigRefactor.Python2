rate = 3


def f(a):
    global rate
    return a * 2 + 1  # [a * 2]


f(1)
assert rate == 3
