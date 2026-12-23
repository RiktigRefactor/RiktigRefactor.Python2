def f(items):
    try:
        return 1 + items[5]  # [items[5]]
    except IndexError:
        return "none"


assert f([]) == "none"
