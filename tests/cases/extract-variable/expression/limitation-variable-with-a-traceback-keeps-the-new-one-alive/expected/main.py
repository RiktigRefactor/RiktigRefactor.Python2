import sys

log = []


class Order(object):
    price = 2

    def __del__(self):
        log.append("deleted")


def total(text):
    try:
        count = int(text)
    except ValueError:
        kind, value, traceback = sys.exc_info()
        count = 0
    subtotal = Order()
    return subtotal.price * count


assert total("x") == 0
# A limitation: after the extraction the order is only deleted when `total` succeeds.
assert total("3") == 6
assert "deleted" in log
