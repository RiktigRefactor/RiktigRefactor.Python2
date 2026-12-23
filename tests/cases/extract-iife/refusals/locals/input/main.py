def text(name):
    return "%(name)s" % locals()  # ["%(name)s" % locals()]


assert text("x") == "x"
