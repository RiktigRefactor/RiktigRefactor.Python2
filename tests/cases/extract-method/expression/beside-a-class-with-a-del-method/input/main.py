class Handle(object):
    def __init__(self, log):
        self.log = log

    def __del__(self):
        self.log.append("closed")

    def doubled(self, price):
        return price * 2  # [price * 2]


log = []
assert Handle(log).doubled(1) == 2
assert log == ["closed"]
