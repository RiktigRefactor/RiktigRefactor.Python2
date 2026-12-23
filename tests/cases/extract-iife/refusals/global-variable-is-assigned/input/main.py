count = 0


def increment():
    global count
    # [
    count = count + 1
    # ]


increment()
assert count == 1
