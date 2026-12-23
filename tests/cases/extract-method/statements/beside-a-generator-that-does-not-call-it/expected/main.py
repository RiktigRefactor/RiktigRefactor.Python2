import contextlib


@contextlib.contextmanager
def opened(log):
    try:
        yield log
    finally:
        log.append("closed")


def moved(price):
    return price * 2

def total(price):
    return moved(price)


log = []
with opened(log):
    assert total(1) == 2
assert log == ["closed"]
