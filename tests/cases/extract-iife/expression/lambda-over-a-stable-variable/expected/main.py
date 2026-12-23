def in_order(names, ranks):
    return (lambda names, ranks: sorted(names, key=lambda name: ranks[name]))(names, ranks)


assert in_order(["a", "b"], {"a": 2, "b": 1}) == ["b", "a"]
