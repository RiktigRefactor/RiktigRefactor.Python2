def outer():
    count = 1

    def read():
        return count, steps.next()  # [steps.next()]
    yield read
    count = 2
    yield count


steps = outer()
read = steps.next()
assert read() == (1, 2)
