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
    with one, note(two):  # [note(two)]
        pass


two = Manager()
f(Manager(), two)
assert log == ["enter", two, "enter", "exit", "exit"]
