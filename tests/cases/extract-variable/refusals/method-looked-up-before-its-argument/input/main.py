class Shop(object):
    def price(self, change):
        return "old"

    def replace(self):
        self.price = lambda change: "new"


def f(shop):
    return shop.price(shop.replace())  # [shop.replace()]


assert f(Shop()) == "old"
