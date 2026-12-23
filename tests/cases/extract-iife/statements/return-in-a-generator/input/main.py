log = []


def numbers(stop):
    yield 1
    # [
    if stop:
        log.append("stopped")
        return
    log.append("ended")
    # ]


assert list(numbers(True)) == [1]
assert list(numbers(False)) == [1]
assert log == ["stopped", "ended"]
