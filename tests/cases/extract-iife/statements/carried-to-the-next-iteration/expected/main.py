def running_totals(items):
    total = 0
    totals = []
    for item in items:
        def _extracted1(total, item):
            total += item
            return total
        total = _extracted1(total, item)
        totals.append(total)
    return totals


assert running_totals([1, 2, 3]) == [1, 3, 6]
