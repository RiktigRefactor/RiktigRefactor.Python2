class Order:
    price = 3

    def total(self, count):
        # [
        self.price += 1
        result = self.price * count
        # ]
        return result


order = Order()
assert order.total(2) == 8
assert (order.price, Order.price) == (4, 3)
