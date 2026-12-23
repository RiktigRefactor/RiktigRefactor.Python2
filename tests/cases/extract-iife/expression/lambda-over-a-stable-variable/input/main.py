def in_order(names, ranks):
    return sorted(names, key=lambda name: ranks[name])  # [sorted(names, key=lambda name: ranks[name])]


assert in_order(["a", "b"], {"a": 2, "b": 1}) == ["b", "a"]
