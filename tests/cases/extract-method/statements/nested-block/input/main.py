def clamp(values, limit):
    result = []
    for value in values:
        if value > limit:
            # [
            excess = value - limit
            result.append(excess)
            # ]
    return result


assert clamp([1, 5, 9], 4) == [1, 5]
