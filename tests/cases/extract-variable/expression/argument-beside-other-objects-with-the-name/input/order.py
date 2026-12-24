class Order(object):
    def load(self, total):
        self.total = total
        return self.__dict__["total"]
