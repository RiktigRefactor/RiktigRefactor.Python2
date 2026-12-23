class _Account(object):
    def __init__(self, balance):
        self.__balance = balance

    def plus(self, __extra):
        return self.__balance + __extra  # [self.__balance + __extra]


assert _Account(5).plus(1) == 6
