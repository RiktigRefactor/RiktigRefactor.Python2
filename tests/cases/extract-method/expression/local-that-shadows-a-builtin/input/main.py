def size(len, items):
    return len(items) + 1  # [len(items)]


assert size(lambda items: 40, []) == 41
