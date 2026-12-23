def step(a):
    _extracted1 = 5
    def _extracted2(a, _extracted1):
        a += _extracted1
        return a
    a = _extracted2(a, _extracted1)
    return a


assert step(1) == 6
