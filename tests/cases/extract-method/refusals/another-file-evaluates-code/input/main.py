from console import evaluate


def total(price):
    return price * 2  # [price * 2]


assert total(1) == 2
assert evaluate("sorted(name for name in __import__('__main__').__dict__ if name[0] != '_')") == ["evaluate", "total"]
