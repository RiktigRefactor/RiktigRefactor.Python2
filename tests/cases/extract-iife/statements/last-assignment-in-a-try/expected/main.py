def parsed(text):
    value = -1
    try:
        def _extracted1(text):
            text = text.strip()
            value = int(text)
            return text, value
        text, value = _extracted1(text)
    except ValueError:
        pass
    return value


assert (parsed(" 7 "), parsed("x")) == (7, -1)
