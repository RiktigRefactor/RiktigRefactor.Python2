looked_up = []


class Proxy(object):
    def __getattr__(self, name):
        looked_up.append(name)
        return 5

    def total(self, count):
        return self.price * count  # [self.price * count]


assert Proxy().total(2) == 10
assert looked_up == ["price"]
