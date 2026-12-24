from console import evaluate


def total(price):
    return price * 2  # [price * 2]


assert total(1) == 2
# A limitation: after the extraction this also lists the new function.
assert "total" in evaluate("__import__('__main__').__dict__.keys()")
