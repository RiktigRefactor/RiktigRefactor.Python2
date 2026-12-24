import sys


class Report(object):
    def names(self):
        # A limitation: after the extraction this lists the variables of the lambda, not those of total.
        return sorted(sys._getframe(1).f_locals)


def total(report, price, rate):
    tax = price * rate
    return (lambda report, tax: len(report.names()) + tax)(report, tax)


assert total(Report(), 1, 2) > 2
