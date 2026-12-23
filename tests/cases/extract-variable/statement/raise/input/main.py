log = []


def note(value):
    log.append(value)
    return value


def f():
    try:
        raise ValueError, note("text")  # [note("text")]
    except ValueError as error:
        return str(error)


assert f() == "text"
assert log == ["text"]
