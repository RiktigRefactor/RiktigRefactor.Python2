def moved(len, items):
    return len(items)

def size(len, items):
    return moved(len, items) + 1


assert size(lambda items: 40, []) == 41
