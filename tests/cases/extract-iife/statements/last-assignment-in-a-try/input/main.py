def parsed(text):
    value = -1
    try:
        # [
        text = text.strip()
        value = int(text)
        # ]
    except ValueError:
        pass
    return value


assert (parsed(" 7 "), parsed("x")) == (7, -1)
