def moved(self, count):
    return self.price * count

class Order(object):
    def __init__(self, price):
        self.price = price

    def total(self, count):
        return moved(self, count)


assert Order(3).total(2) == 6
