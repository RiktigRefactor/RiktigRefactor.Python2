def step(a):
    # [
    a += 1
    b = """x
y"""
    # ]
    return a, b


assert step(1) == (2, "x\ny")
