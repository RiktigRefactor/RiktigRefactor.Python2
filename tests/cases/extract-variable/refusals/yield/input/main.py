def f():
    x = [(yield 1)]  # [(yield 1)]
    yield x


assert f().next() == 1
