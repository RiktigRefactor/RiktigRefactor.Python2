def sign(n):
    name = "zero"
    if n > 0:
        name = "plus"
    elif n < 0:
        def _extracted1():
            name = "minus"
            return name
        name = _extracted1()
    return name


assert (sign(1), sign(0), sign(-1)) == ("plus", "zero", "minus")
