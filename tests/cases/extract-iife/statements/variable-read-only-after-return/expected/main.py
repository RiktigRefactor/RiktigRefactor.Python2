def total(price, discount):
    def _extracted1(price, discount):
        return price
        return price - discount
    return _extracted1(price, discount)


assert total(3, 1) == 3
