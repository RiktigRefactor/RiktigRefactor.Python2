import patches


def show(value):
    return "old"


def f():
    return show(patches.apply("show"))  # [patches.apply("show")]


assert f() == "old"
