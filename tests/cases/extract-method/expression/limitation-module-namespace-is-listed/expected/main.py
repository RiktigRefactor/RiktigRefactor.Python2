def moved(price):
    return price * 2

def total(price):
    return moved(price)


public = [name for name in globals().keys() if not name.startswith("_")]
assert total(1) == 2
# A limitation: after the extraction this also lists the new function.
assert "total" in public
