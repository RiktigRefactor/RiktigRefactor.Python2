def numbers():
    # [
    yield 1
    # ]
    yield 2


assert list(numbers()) == [1, 2]
