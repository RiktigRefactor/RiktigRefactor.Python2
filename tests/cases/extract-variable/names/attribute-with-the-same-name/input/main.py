class Order(object):
    def __init__(self):
        self.total = 2

    def double(self):
        return self.total * 2  # [self.total]


assert Order().double() == 4
