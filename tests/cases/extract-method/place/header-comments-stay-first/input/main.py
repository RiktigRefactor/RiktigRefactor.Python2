#!/usr/bin/env python
# coding: latin-1
# The first function.
def label(price):
    return u"£%d" % price  # [u"£%d" % price]


assert label(3) == u"\xa33"
