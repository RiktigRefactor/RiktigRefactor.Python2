def label(count):
    text = "none"
    # [
    if count:
        text = str(count)
    # ]
    return text


assert (label(2), label(0)) == ("2", "none")
