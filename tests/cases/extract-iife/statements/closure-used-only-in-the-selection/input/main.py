def ranked(names, ranks):
    # [
    weight = 2
    result = sorted(names, key=lambda name: ranks[name] * weight)
    # ]
    return result


assert ranked(["a", "b"], {"a": 2, "b": 1}) == ["b", "a"]
