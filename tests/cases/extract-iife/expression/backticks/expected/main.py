def shown(value):
    return "<" + (lambda value: `value`)(value) + ">"


assert shown("a") == "<'a'>"
