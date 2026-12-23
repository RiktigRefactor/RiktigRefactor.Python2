import os


def close(order, exit=os._exit, TypeError=TypeError):
    try:
        total = 1 + abs(2)  # [abs(2)]
    except TypeError:
        exit(1)


class Order(object):
    pass


Order.__del__ = close
order = Order()
