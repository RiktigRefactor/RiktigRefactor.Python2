def running_totals(items):
    total = 0
    totals = []
    for item in items:
        # [
        total += item
        # ]
        totals.append(total)
    return totals


assert running_totals([1, 2, 3]) == [1, 3, 6]
