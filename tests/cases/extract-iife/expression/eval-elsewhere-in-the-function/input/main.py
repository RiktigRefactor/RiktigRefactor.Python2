def total(price, formula):
    rate = eval(formula)
    return price * rate + 1  # [price * rate]


assert total(2, "price + 1") == 7
