def step(a):
    # before
    # [
    a += 1
    # between
    a *= 2
    # ]
    # after
    return a


assert step(1) == 4
