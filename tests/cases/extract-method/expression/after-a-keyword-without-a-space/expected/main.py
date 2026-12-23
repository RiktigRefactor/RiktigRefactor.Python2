def moved(a, b):
    return (a - b)

def negated(a, b):
    return moved(a, b)


assert negated(1, 3) == -2
