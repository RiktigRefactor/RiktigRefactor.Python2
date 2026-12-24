from orders import pending


class Shop(object):
    def close(self, price):
        return price * 2  # [price * 2]


waiting = pending(Shop(), 1)
assert waiting.next() == 1
waiting.close()  # a limitation: when the interpreter exits, it is too late
