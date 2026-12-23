def evens(items):
    result = []
    for item in items:
        # [
        if item % 2:
            continue
        # ]
        result.append(item)
    return result


assert evens([1, 2]) == [2]
