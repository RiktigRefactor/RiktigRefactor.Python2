import sys

def moved(value):
    return value * 2

if sys.version_info[0] == 3:
    double = None
# Python 2
else:
    def double(value):
        return moved(value)
    assert double(2) == 4
