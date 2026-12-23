from plugins import install


def load():
    install("le" + "n", lambda items: 99)
    return [1]


def count():
    return len(load())  # [load()]


assert count() == 1
