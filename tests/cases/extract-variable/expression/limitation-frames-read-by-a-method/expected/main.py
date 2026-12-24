import sys


class Report(object):
    def names(self):
        # A limitation: after the extraction this also lists the new variable.
        return sorted(sys._getframe(1).f_locals)


def total(report, price, count):
    subtotal = price * count
    cost = subtotal + 1
    return cost, report.names()


cost, names = total(Report(), 2, 3)
assert cost == 7
assert "price" in names
