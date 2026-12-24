from report import names_of_caller


def total(price):
    tax = price * 2  # [price * 2]
    return names_of_caller(), tax


assert total(1) == (["price", "tax"], 2)
