import StringIO
import sys


def run(a):
    return input()  # [input()]


sys.stdin = StringIO.StringIO("a + 1\n")
sys.stdout = StringIO.StringIO()
assert run(1) == 2
