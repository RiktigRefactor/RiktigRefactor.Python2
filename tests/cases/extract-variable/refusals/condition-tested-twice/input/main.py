class Coin(object):
    tests = 0

    def __nonzero__(self):
        self.tests += 1
        return self.tests % 2 == 0


def f(coin):
    if coin and 1:  # [coin and 1]
        return "yes"
    return "no"


assert f(Coin()) == "no"
