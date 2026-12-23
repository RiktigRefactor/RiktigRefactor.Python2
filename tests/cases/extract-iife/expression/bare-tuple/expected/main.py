def swapped(a, b):
    return (lambda b, a: (b, a))(b, a)


assert swapped(1, 2) == (2, 1)
