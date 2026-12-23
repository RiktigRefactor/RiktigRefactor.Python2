import os


def pending(shop, price, exit=os._exit, TypeError=TypeError):
    try:
        yield price
    finally:
        try:
            shop.close(price)
        except TypeError:
            exit(1)
