import sys


def apply(name):
    setattr(sys.modules["__main__"], name, lambda value: "new")
