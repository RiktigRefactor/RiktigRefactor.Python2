def step(a):
    # before
    def _extracted1(a):
        a += 1
        # between
        a *= 2
        return a
    a = _extracted1(a)
    # after
    return a


assert step(1) == 4
