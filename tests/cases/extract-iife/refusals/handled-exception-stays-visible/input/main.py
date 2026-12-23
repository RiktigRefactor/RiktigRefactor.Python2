import sys


def run():
    # [
    try:
        int("x")
    except ValueError:
        pass
    # ]
    return sys.exc_info()[0]


assert run() is ValueError
