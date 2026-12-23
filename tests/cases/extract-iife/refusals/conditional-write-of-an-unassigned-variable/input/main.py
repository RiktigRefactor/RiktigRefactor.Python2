def run(flag):
    # [
    if flag:
        value = 1
    # ]
    if flag:
        return value
    return 0


assert (run(True), run(False)) == (1, 0)
