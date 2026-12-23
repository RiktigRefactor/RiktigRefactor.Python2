from watching import watch


class Shop(object):
    def close(self, price):
        return price * 2  # [price * 2]


class Order(object):
    pass


order = Order()
watch(order, Shop())
