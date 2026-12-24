def number(text, log):
    def _extracted1(text):
        try:
            value = int(text)
        except ValueError:
            value = 0
        return value
    value = _extracted1(text)
    log.append(value)
    return value + 1


log = []
assert (number("1", log), number("x", log)) == (2, 1)
assert log == [1, 0]
