class Account(object):
    def twice(self, __amount):
        return (lambda __amount: __amount + _Account__amount)(__amount)


assert Account().twice(4) == 8
