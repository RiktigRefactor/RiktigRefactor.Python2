def f(a, b, c):
    extracted = (a  # the first
        + b)
    return (
        extracted
        + c
    )


assert f(1, 2, 3) == 6
