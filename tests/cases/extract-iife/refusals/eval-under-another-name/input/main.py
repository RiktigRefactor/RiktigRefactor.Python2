evaluate = eval


def run(a):
    return evaluate("a + 1")  # [evaluate("a + 1")]


assert run(1) == 2
