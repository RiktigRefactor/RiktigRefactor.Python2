import os


class Handle(object):
    def __del__(self, exit=os._exit, TypeError=TypeError):
        try:
            self.close()
        except TypeError:
            exit(1)
