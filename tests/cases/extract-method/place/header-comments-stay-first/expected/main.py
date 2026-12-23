#!/usr/bin/env python
# coding: latin-1
def moved(price):
    return u"£%d" % price

# The first function.
def label(price):
    return moved(price)


assert label(3) == u"\xa33"
