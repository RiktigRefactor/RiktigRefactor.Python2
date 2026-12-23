import sys

log = []


def parse(text):
    log.append("start")
    def _extracted1(text):
        try:
            return int(text)
        except ValueError:
            return sys.exc_info()[0].__name__
        finally:
            log.append("finally")
    return _extracted1(text)


assert parse("7") == 7
assert parse("x") == "ValueError"
assert sys.exc_info()[0] is None
assert log == ["start", "finally"] * 2
