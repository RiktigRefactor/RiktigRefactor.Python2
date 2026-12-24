from handles import Handle


class Order(Handle):
    def __init__(self, price):
        self.price = price

    def close(self):
        self.total = self.price * 2  # [self.price * 2]


order = Order(1)
total = order
del order
total.close()
assert total.total == 2
del total  # a limitation: when the interpreter exits, it is too late
