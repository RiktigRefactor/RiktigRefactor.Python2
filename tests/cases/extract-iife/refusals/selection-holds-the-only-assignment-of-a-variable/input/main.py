total = "global"


def price(is_early):
    if is_early:
        return total
    # [
    total = 5
    return total
    # ]


assert price(False) == 5
try:
    price(True)
    raise AssertionError("no error")
except UnboundLocalError:
    pass
