log = []


def note(value):
    log.append(value)
    return value


def call_at_once(cls):
    try:
        cls().f()
    except NameError:
        log.append("no name")
    return cls


@call_at_once
class Thing(object):
    def __init__(self, value=0):
        pass

    def f(self):
        return Thing(note(1))  # [note(1)]


assert log == ["no name"]
