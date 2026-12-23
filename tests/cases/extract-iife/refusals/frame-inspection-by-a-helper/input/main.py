import sys


def caller_value(name):
    return sys._getframe(1).f_locals[name]


def run(a):
    b = a
    return caller_value("b")  # [caller_value("b")]


assert run(1) == 1
