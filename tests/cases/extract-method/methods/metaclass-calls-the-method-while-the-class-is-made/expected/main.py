class Registry(type):
    def __init__(cls, name, bases, members):
        type.__init__(cls, name, bases, members)
        cls.key = cls.make_key(3)


def moved(number):
    return number * 10

class Order(object):
    __metaclass__ = Registry

    @staticmethod
    def make_key(number):
        return moved(number)


assert Order.key == 30
