import os
import weakref


def forget(reference, exit=os._exit, TypeError=TypeError):
    try:
        total = 1 + abs(2)  # [abs(2)]
    except TypeError:
        exit(1)


class Order(object):
    pass


order = Order()
weakref.reference = weakref.ref(order, forget)
