from formulas import calculate


def area(width, height):
    return calculate("width * height") + 0  # [calculate("width * height")]


assert area(2, 3) == 6
