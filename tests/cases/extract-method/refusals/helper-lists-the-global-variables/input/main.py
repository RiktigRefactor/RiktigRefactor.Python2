def public_names():
    return sorted(name for name in globals() if name[0] != "_")


def total(price):
    cost = price * 2  # [price * 2]
    return cost, public_names()


assert total(1) == (2, ["public_names", "total"])
