import StringIO


def show(value, out):
    print >>out, (lambda value: value + 1)(value), value


out = StringIO.StringIO()
show(3, out)
assert out.getvalue() == "4 3\n"
