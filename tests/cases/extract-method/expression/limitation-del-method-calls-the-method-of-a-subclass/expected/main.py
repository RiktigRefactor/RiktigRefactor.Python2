from handles import Handle


def _moved(self):
    return self.price * 2

class Order(Handle):
    def __init__(self, price):
        self.price = price

    def close(self):
        self.total = _moved(self)


order = Order(1)
total = order
del order
total.close()
assert total.total == 2
del total  # a limitation: when the interpreter exits, it is too late
