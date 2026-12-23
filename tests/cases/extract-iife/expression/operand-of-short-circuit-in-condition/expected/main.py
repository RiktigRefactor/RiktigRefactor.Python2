def both(a, b):
    if a and (lambda b: b > 1)(b):
        return "yes"
    return "no"


assert both(1, 2) == "yes" and both(0, 2) == "no"
