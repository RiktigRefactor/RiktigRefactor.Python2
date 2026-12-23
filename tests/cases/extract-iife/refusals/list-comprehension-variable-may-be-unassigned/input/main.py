def run(items, log):
    doubled = [item * 2 for item in items]
    try:
        # [
        log.append("ran")
        log.append(item)
        # ]
    except NameError:
        pass
    return log


assert run([], []) == ["ran"]
