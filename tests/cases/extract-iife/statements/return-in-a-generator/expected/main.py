log = []


def numbers(stop):
    yield 1
    def _extracted1(stop):
        if stop:
            log.append("stopped")
            return
        log.append("ended")
    _extracted1(stop)


assert list(numbers(True)) == [1]
assert list(numbers(False)) == [1]
assert log == ["stopped", "ended"]
