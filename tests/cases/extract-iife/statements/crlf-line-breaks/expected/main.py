def step(a):
    def _extracted1(a):
        a += 1
        b = """x
y"""
        return a, b
    a, b = _extracted1(a)
    return a, b


assert step(1) == (2, "x\ny")
