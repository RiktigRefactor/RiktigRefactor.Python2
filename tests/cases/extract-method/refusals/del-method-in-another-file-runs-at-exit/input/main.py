from handles import Handle


class Order(Handle):
    def __init__(self, price):
        self.price = price

    def close(self):
        self.total = self.price * 2  # [self.price * 2]


order = Order(1)
