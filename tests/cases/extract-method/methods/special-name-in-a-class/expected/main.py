def moved(self, other):
    return self.__class__ is other.__class__

class Order(object):
    def __init__(self, price):
        self.price = price

    def same(self, other):
        return moved(self, other)


assert Order(1).same(Order(2))
