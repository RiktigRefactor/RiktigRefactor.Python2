import sys


def kinds(text):
    # [
    try:
        int(text)
    except ValueError:
        text = None
    # ]
    try:
        return text.upper()
    except AttributeError:
        return sys.exc_info()[0]


assert kinds("x") is AttributeError
