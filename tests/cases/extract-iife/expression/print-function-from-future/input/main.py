from __future__ import print_function

import StringIO


def show(value, out):
    print(value, "!", sep="", file=out)  # [value]


out = StringIO.StringIO()
show(3, out)
assert out.getvalue() == "3!\n"
