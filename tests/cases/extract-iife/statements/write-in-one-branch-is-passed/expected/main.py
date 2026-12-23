def label(count):
    text = "none"
    def _extracted1(count, text):
        if count:
            text = str(count)
        return text
    text = _extracted1(count, text)
    return text


assert (label(2), label(0)) == ("2", "none")
