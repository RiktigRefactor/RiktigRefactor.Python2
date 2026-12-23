def moved(a):
    b = a + 1
    c = b * 2
    return b, c

def run(a):
    b, c = moved(a)
    return c


assert run(1) == 4
