total = 1


def add():
    global total
    total += 10
    return total


def f():
    return total - add()  # [add()]


assert f() == -10
