import os


class Order(object):
    def __del__(self, exit=os._exit, TypeError=TypeError):
        try:
            total = 1 + abs(2)  # [abs(2)]
        except TypeError:
            exit(1)


order = Order()
