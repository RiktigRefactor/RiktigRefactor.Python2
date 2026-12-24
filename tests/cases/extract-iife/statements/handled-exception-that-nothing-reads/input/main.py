def number(text, log):
    # [
    try:
        value = int(text)
    except ValueError:
        value = 0
    # ]
    log.append(value)
    return value + 1


log = []
assert (number("1", log), number("x", log)) == (2, 1)
assert log == [1, 0]
