def finish(stop, log):
    if stop:
        return
    log.append("ended")

def numbers(stop, log):
    yield 1
    finish(stop, log)


log = []
assert list(numbers(True, log)) == [1]
assert log == []
assert list(numbers(False, log)) == [1]
assert log == ["ended"]
