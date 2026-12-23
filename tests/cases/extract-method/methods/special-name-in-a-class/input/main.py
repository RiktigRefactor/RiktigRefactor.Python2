class Order(object):
    def __init__(self, price):
        self.price = price

    def same(self, other):
        return self.__class__ is other.__class__  # [self.__class__ is other.__class__]


assert Order(1).same(Order(2))
