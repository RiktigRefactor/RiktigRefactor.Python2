log = []


def note(value):
    log.append(value)
    return value


class Manager(object):
    def __enter__(self):
        log.append("enter")

    def __exit__(self, *exception):
        log.append("exit")


def f(one, two):
    extracted = note(one)
    with extracted, two:
        pass


one = Manager()
f(one, Manager())
assert log == [one, "enter", "enter", "exit", "exit"]
