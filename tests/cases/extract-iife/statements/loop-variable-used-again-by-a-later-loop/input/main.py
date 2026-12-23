def sums(xs, ys):
    total = 0
    for i in xs:
        total += i
    # [
    for i in ys:
        total += i * 10
    # ]
    for i in xs:
        total += i
    return total


assert sums([1], [2]) == 22
