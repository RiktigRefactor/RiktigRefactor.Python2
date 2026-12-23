def limited(value, limit):
    # [
    if value > limit:
        value = limit
    # ]
    return value


assert (limited(5, 3), limited(1, 3)) == (3, 1)
