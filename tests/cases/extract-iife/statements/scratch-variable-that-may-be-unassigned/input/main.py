def total(items):
    result = 0
    # [
    for item in items:
        result += item
    # ]
    return result


assert (total([]), total([1, 2])) == (0, 3)
