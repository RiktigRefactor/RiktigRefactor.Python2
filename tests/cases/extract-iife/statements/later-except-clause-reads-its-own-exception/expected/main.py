import sys


def kinds(text):
    def _extracted1(text):
        try:
            int(text)
        except ValueError:
            text = None
        return text
    text = _extracted1(text)
    try:
        return text.upper()
    except AttributeError:
        return sys.exc_info()[0]


assert kinds("x") is AttributeError
