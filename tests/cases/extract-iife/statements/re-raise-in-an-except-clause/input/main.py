def convert(text, log):
    try:
        return int(text)
    except ValueError:
        # [
        log.append(text)
        raise
        # ]


log = []
try:
    convert("x", log)
except ValueError as error:
    assert "invalid literal" in str(error) and log == ["x"]
else:
    assert False
