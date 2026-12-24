import sys


def filled(template, depth):
    return template % sys._getframe(depth).f_locals
