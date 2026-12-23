total = 1


def reset():
    global total
    total = 100
    return 1


def f():
    global total
    total += reset()  # [reset()]


f()
assert total == 2
