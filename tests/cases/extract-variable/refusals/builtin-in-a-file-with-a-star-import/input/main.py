from tools import *


def load():
    tools.replace()
    return [1]


def count():
    return len(load())  # [load()]


assert count() == 1
