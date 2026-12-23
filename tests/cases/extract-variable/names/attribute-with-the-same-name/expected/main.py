class Order(object):
    def __init__(self):
        self.total = 2

    def double(self):
        total = self.total
        return total * 2


assert Order().double() == 4
