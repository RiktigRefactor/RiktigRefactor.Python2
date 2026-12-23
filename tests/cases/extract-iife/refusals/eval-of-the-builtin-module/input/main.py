import __builtin__ as builtins


def run(a):
    return builtins.eval("a + 1")  # [builtins.eval("a + 1")]


assert run(1) == 2
