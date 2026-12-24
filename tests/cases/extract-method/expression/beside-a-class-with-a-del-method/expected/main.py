def moved(price):
    return price * 2

class Handle(object):
    def __init__(self, log):
        self.log = log

    def __del__(self):
        self.log.append("closed")

    def doubled(self, price):
        return moved(price)


log = []
assert Handle(log).doubled(1) == 2
assert log == ["closed"]
