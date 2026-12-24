import os

from prices import total


class Handle(object):
    def __del__(self):
        self.close()

    def close(self, exit=os._exit, TypeError=TypeError):
        try:
            total(1)
        except TypeError:
            exit(1)
