from orders import pending


def _moved(price):
    return price * 2

class Shop(object):
    def close(self, price):
        return _moved(price)


waiting = pending(Shop(), 1)
assert waiting.next() == 1
waiting.close()  # a limitation: when the interpreter exits, it is too late
