def convert(text, log):
    try:
        return int(text)
    except ValueError:
        def _extracted1(log, text):
            log.append(text)
            raise
        _extracted1(log, text)


log = []
try:
    convert("x", log)
except ValueError as error:
    assert "invalid literal" in str(error) and log == ["x"]
else:
    assert False
