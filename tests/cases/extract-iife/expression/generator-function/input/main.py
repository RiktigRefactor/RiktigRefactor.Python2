def doubled(items):
    for item in items:
        yield item * 2  # [item * 2]


assert list(doubled([1, 2])) == [2, 4]
