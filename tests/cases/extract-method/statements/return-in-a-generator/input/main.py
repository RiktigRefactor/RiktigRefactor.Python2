def numbers(stop, log):
    yield 1
    # [
    if stop:
        return
    log.append("ended")
    # ]


log = []
assert list(numbers(True, log)) == [1]
assert log == []
assert list(numbers(False, log)) == [1]
assert log == ["ended"]
