"""The module."""
from __future__ import print_function
def moved(value):
    print(value, end="!")

def show(value):
    moved(value)


show(3)
assert __doc__ == "The module."
