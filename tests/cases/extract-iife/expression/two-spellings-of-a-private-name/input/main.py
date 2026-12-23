class Account(object):
    def twice(self, __amount):
        return __amount + _Account__amount  # [__amount + _Account__amount]


assert Account().twice(4) == 8
