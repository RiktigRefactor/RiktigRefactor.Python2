from watching import watch


def _moved(price):
    return price * 2

class Shop(object):
    def close(self, price):
        return _moved(price)


class Order(object):
    pass


order = Order()
watch(order, Shop())
assert Shop().close(1) == 2
del order  # a limitation: when the interpreter exits, it is too late
