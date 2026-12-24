def total(price):
    def rate():
        return eval("'tax' in globals()")

    return price * 2, rate()  # [price * 2]


assert total(1) == (2, False)
