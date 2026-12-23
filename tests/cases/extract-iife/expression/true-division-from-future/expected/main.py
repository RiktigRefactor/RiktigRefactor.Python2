from __future__ import division


def half(n):
    return (lambda n: n / 2)(n)


assert half(3) == 1.5
