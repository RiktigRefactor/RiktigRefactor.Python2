def moved((x, y), dx):
    # [
    x, y = x + dx, y
    # ]
    return x, y


assert moved((1, 2), 3) == (4, 2)
