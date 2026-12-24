import sys


class Log(object):
    def caller(self):
        # A limitation: after the extraction this gives the name of the new function.
        return sys._getframe(1).f_code.co_name


def total(log, price):
    return log.caller(), price * 2  # [log.caller()]


name, cost = total(Log(), 1)
assert name
assert cost == 2
