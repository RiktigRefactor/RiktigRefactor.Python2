class Swallow(object):
    def __enter__(self):
        pass

    def __exit__(self, *exception):
        return True


def run(log):
    with Swallow():
        value = int("x")
    try:
        # [
        log.append("ran")
        log.append(value)
        # ]
    except NameError:
        pass
    return log


assert run([]) == ["ran"]
