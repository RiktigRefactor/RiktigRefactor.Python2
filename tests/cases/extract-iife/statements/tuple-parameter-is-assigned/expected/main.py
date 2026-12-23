def moved((x, y), dx):
    def _extracted1(x, dx, y):
        x, y = x + dx, y
        return x, y
    x, y = _extracted1(x, dx, y)
    return x, y


assert moved((1, 2), 3) == (4, 2)
