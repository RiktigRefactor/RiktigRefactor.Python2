def total(price, formula):
    rate = eval(formula)
    return (lambda price, rate: price * rate)(price, rate) + 1


assert total(2, "price + 1") == 7
