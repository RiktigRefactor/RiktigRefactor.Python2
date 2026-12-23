def countdown(n):
    log = []
    while n:
        def _extracted1(log, n):
            log.append(n)
            n = n - 1
            return n
        n = _extracted1(log, n)
    return log


assert countdown(3) == [3, 2, 1]
