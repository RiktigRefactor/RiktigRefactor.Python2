import sys


class Log(object):
    def problems(self):
        # A limitation: after the extraction, there is no exception to see here.
        return [sys.exc_info()[0]]


def run(text, log):
    def _extracted1(text):
        try:
            int(text)
        except ValueError:
            pass
    _extracted1(text)
    return log.problems()


assert len(run("x", Log())) == 1
