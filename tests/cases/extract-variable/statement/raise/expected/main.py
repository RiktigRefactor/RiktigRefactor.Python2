log = []


def note(value):
    log.append(value)
    return value


def f():
    try:
        extracted = note("text")
        raise ValueError, extracted
    except ValueError as error:
        return str(error)


assert f() == "text"
assert log == ["text"]
