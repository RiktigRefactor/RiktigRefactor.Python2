def doubled(items):
    for item in items:
        yield (lambda item: item * 2)(item)


assert list(doubled([1, 2])) == [2, 4]
