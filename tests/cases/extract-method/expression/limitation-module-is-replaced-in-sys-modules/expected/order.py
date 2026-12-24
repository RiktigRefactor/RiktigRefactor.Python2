import sys


def moved(price):
    return price * 2

class Order(object):
    # A limitation: without this reference to the module, its variables would be None after the last line,
    # so total could not call the new function.
    module = sys.modules[__name__]

    def total(self, price):
        return moved(price)


sys.modules[__name__] = Order()
