class Resource(object):
    def __init__(self, log):
        self.log = log

    def __del__(self):
        self.log.append("closed")


def use(log, is_new):
    resource = None
    # [
    if is_new:
        resource = Resource(log)
    # ]
    log.append("working")


log = []
use(log, True)
assert log == ["working", "closed"]
