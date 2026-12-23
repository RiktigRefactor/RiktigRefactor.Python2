class Counted(object):
    tests = 0

    def __nonzero__(self):
        Counted.tests += 1
        return False


def run(a, b):
    if a and b:  # [a and b]
        return "both"
    return "not both"


assert run(Counted(), 1) == "not both"
assert Counted.tests == 1
