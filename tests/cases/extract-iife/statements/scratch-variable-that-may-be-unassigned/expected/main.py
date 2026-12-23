def total(items):
    result = 0
    def _extracted1(items, result):
        for item in items:
            result += item
        return result
    result = _extracted1(items, result)
    return result


assert (total([]), total([1, 2])) == (0, 3)
