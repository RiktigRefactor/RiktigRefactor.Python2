def moved(value, limit, result):
    excess = value - limit
    result.append(excess)
    return excess

def clamp(values, limit):
    result = []
    for value in values:
        if value > limit:
            excess = moved(value, limit, result)
    return result


assert clamp([1, 5, 9], 4) == [1, 5]
