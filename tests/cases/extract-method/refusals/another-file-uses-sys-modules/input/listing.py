import sys


def names():
    return sorted(name for name in dir(sys.modules["__main__"]) if name[0] != "_")
