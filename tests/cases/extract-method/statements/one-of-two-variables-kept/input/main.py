def pick(flag, a):
    # [
    if flag:
        a = 1
    b = a
    # ]
    return a, b


assert pick(False, 7) == (7, 7)
assert pick(True, 7) == (1, 1)
