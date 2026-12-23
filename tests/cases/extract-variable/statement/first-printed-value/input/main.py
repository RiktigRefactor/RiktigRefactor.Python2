log = []


def note(value):
    log.append(value)
    return value


class Output(object):
    def write(self, text):
        log.append(text)


def f(out):
    print >>out, note(1), "end"  # [note(1)]


f(Output())
assert log == [1, "1", " ", "end", "\n"]
