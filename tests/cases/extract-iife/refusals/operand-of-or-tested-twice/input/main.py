class Counted(object):
    tests = 0

    def __nonzero__(self):
        Counted.tests += 1
        return False


def run(a, b, c):
    return (a and b) or c  # [a and b]


assert run(Counted(), 1, 2) == 2
assert Counted.tests == 1
