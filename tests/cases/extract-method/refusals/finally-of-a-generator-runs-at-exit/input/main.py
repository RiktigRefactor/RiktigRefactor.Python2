import os


def orders(price, exit=os._exit, TypeError=TypeError):
    try:
        yield price
    finally:
        try:
            price = price * 2  # [price * 2]
        except TypeError:
            exit(1)


pending = orders(1)
assert pending.next() == 1
