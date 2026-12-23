log = []


def note(value):
    log.append(value)
    return value


class Output(object):
    def write(self, text):
        log.append(text)


def f(out, a):
    print >>out, a, note(2)  # [note(2)]


f(Output(), 1)
assert log == ["1", 2, " ", "2", "\n"]
