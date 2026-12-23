class Resource(object):
    def __init__(self, log):
        self.log = log

    def __del__(self):
        self.log.append("closed")


def use(log):
    # [
    resource = Resource(log)
    # ]
    log.append("working")


log = []
use(log)
assert log == ["working", "closed"]
