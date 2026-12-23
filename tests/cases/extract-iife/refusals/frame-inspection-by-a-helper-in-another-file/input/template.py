import sys


def filled(template):
    return template % sys._getframe(1).f_locals
