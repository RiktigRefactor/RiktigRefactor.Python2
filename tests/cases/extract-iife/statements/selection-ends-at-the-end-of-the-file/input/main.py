import atexit


def main():
    log = []
    atexit.register(check, log)
    # [
    log.append(1)
    log.append(2)
    # ]


def check(log):
    assert log == [1, 2]


if __name__ == "__main__": main()
