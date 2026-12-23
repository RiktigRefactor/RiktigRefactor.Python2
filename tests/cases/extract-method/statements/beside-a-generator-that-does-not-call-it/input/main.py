import contextlib


@contextlib.contextmanager
def opened(log):
    try:
        yield log
    finally:
        log.append("closed")


def total(price):
    return price * 2  # [price * 2]


log = []
with opened(log):
    assert total(1) == 2
assert log == ["closed"]
