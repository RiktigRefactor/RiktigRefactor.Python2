import StringIO


def show(out, a):
    # [
    print >>out, a,
    print >>out, a
    # ]
    print >>out, "end"


out = StringIO.StringIO()
show(out, 1)
assert out.getvalue() == "1 1\nend\n"
