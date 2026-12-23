def ranked(names, ranks):
    def _extracted1(names, ranks):
        weight = 2
        result = sorted(names, key=lambda name: ranks[name] * weight)
        return result
    result = _extracted1(names, ranks)
    return result


assert ranked(["a", "b"], {"a": 2, "b": 1}) == ["b", "a"]
