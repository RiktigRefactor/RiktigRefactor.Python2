import os


class Order(object):
    def close(self):
        return self.price * 2  # [self.price * 2]

    def __del__(self, exit=os._exit, TypeError=TypeError):
        self.price = 1
        try:
            self.close()
        except TypeError:
            exit(1)


order = Order()
