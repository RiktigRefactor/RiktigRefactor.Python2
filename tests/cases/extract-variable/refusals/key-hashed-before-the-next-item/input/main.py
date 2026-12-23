log = []


def note(value):
    log.append(value)
    return value


class Key(object):
    def __hash__(self):
        log.append("hash")
        return 1


def f(key):
    return {key: 0, "b": note(1)}  # [note(1)]


f(Key())
assert log == ["hash", 1]
