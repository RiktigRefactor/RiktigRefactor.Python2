import sys

log = []


class Order(object):
    def __del__(self):
        log.append("deleted")


def total(text):
    order = Order()
    try:
        return int(text)
    except ValueError:
        return sys.exc_info()[0].__name__  # [sys.exc_info()]


assert total("x") == "ValueError"
sys.exc_clear()
assert log == ["deleted"]
