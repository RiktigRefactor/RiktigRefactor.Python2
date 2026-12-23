def f(a, b, c):
    return (
        # [
        a  # the first
        + b
        # ]
        + c
    )


assert f(1, 2, 3) == 6
