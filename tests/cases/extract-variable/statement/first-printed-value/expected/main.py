log = []


def note(value):
    log.append(value)
    return value


class Output(object):
    def write(self, text):
        log.append(text)


def f(out):
    extracted = note(1)
    print >>out, extracted, "end"


f(Output())
assert log == [1, "1", " ", "end", "\n"]
