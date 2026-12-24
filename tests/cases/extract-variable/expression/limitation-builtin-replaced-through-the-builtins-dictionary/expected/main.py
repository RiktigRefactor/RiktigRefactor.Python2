from plugins import install


def load():
    return [1]


def count():
    # A limitation: if load called install, the extraction would change which len is called.
    loaded = load()
    return len(loaded)


assert count() == 1
install("le" + "n", lambda items: 99)
assert count() == 99
