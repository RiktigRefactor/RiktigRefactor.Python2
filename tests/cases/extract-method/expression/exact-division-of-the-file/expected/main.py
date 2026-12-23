from __future__ import division


def moved(value):
    return value / 2

def half(value):
    return moved(value)


assert half(3) == 1.5
