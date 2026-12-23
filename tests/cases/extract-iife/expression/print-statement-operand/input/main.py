import StringIO


def show(value, out):
    print >>out, value + 1, value  # [value + 1]


out = StringIO.StringIO()
show(3, out)
assert out.getvalue() == "4 3\n"
