def step(a, b):
    # [
    a += 1

    b = """x
    y""" * a  # text
    # ]
    return a, b


assert step(1, 0) == (2, "x\n    yx\n    y")
