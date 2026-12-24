import os


def orders(price, exit=os._exit, TypeError=TypeError, BaseException=BaseException):
    try:
        yield price
    except:
        try:
            price = price * 2  # [price * 2]
        except TypeError:
            exit(1)


pending = orders(1)
assert pending.next() == 1
