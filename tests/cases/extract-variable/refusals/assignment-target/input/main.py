def f(items):
    items[0] = 1  # [items[0]]
    return items


assert f([5]) == [1]
