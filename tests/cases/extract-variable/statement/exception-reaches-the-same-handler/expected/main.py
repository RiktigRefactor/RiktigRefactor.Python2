def f(items):
    try:
        extracted = items[5]
        return 1 + extracted
    except IndexError:
        return "none"


assert f([]) == "none"
