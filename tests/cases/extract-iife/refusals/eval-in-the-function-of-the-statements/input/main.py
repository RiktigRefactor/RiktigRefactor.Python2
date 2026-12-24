def total(price):
    # [
    price += 1
    tax = price * 2
    # ]
    return eval("price + tax")


assert total(1) == 6
