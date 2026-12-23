def outer(log):
    step = 1

    def read(advance):
        return (advance(), step)  # [(advance(), step)]

    yield read
    step = 2
    yield


generator = outer([])
read = generator.next()
assert read(generator.next) == (None, 2)
