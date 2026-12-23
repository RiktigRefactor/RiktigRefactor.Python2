import os
import weakref

watched = []


def watch(order, shop, exit=os._exit, TypeError=TypeError):
    def forget(reference):
        try:
            shop.close(1)
        except TypeError:
            exit(1)

    watched.append(weakref.ref(order, forget))
