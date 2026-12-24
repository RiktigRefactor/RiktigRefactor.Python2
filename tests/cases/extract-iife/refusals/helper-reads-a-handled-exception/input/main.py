import sys


def problem():
    return last_problem()


def last_problem():
    return sys.exc_info()[0]


def run(text):
    # [
    try:
        int(text)
    except ValueError:
        pass
    # ]
    return problem()


assert run("x") is ValueError
