def run(a):
    if a: a = 2  # [a = 2]
    return a


assert run(1) == 2
