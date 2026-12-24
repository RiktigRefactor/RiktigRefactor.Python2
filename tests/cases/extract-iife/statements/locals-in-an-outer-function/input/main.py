def outer(price):
    def total(rate):
        # [
        rate += 1
        tax = price * rate
        # ]
        return tax

    return total(1), sorted(locals())


assert outer(2) == (4, ["price", "total"])
