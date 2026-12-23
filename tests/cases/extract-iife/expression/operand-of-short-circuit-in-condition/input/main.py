def both(a, b):
    if a and b > 1:  # [b > 1]
        return "yes"
    return "no"


assert both(1, 2) == "yes" and both(0, 2) == "no"
