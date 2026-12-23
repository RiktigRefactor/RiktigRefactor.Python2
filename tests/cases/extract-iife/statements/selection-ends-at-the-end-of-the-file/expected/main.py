import atexit


def main():
    log = []
    atexit.register(check, log)
    def _extracted1(log):
        log.append(1)
        log.append(2)
    _extracted1(log)


def check(log):
    assert log == [1, 2]


if __name__ == "__main__": main()
