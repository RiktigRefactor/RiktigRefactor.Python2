def sums(xs, ys):
    total = 0
    for i in xs:
        total += i
    def _extracted1(ys, total):
        for i in ys:
            total += i * 10
        return total
    total = _extracted1(ys, total)
    for i in xs:
        total += i
    return total


assert sums([1], [2]) == 22
