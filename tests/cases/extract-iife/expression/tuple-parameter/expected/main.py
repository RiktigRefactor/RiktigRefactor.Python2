def distance((x, y), z):
    return (lambda x, y: x * x + y * y)(x, y) + z


assert distance((3, 4), 1) == 26
