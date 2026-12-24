class Order(object):
    def __init__(self):
        self.price = 1


def fields(order):
    return sorted(vars(order))  # [vars(order)]


assert fields(Order()) == ["price"]
