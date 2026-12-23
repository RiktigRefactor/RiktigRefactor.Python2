class Order(object):
    def __init__(self, price):
        self.__price = price

    def total(self):
        return self.__price * 2  # [self.__price * 2]


assert Order(1).total() == 2
