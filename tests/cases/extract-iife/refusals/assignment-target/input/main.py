def run(items):
    items[0] = 2  # [items[0]]
    return items


assert run([1]) == [2]
