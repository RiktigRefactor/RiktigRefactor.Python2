def run(a, log):
    del a
    try:
        return log.append("ran") or a  # [log.append("ran") or a]
    except NameError:
        return log


assert run(1, []) == ["ran"]
