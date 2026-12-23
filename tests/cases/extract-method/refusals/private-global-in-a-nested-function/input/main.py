_Order__rate = 3


class Order(object):
    def total(self, price):
        def inner():
            return price * __rate  # [price * __rate]
        return inner()


assert Order().total(1) == 3
