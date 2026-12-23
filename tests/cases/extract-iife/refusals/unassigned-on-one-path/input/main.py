def run(flag, log):
    if flag:
        value = 1
    try:
        return log.append("ran") or value  # [log.append("ran") or value]
    except NameError:
        return log


assert run(False, []) == ["ran"]
