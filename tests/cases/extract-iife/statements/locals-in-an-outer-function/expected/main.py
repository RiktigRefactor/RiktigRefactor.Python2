def outer(price):
    def total(rate):
        def _extracted1(rate, price):
            rate += 1
            tax = price * rate
            return rate, tax
        rate, tax = _extracted1(rate, price)
        return tax

    return total(1), sorted(locals())


assert outer(2) == (4, ["price", "total"])
