import sys


class Swallow(object):
    def __enter__(self):
        pass

    def __exit__(self, *exception):
        return True


def run():
    # [
    with Swallow():
        int("x")
    # ]
    return sys.exc_info()[0]


assert run() is ValueError
