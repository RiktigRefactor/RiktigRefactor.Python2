import sys

if sys.version_info[0] == 3:
    double = None
# Python 2
else:
    def double(value):
        return value * 2  # [value * 2]
    assert double(2) == 4
