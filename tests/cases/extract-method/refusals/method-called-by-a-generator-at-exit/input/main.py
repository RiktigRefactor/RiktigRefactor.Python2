import os


class Shop(object):
    def close(self, price):
        return price * 2  # [price * 2]

    def orders(self, price, exit=os._exit, TypeError=TypeError):
        try:
            yield price
        finally:
            try:
                self.close(price)
            except TypeError:
                exit(1)


pending = Shop().orders(1)
assert pending.next() == 1
