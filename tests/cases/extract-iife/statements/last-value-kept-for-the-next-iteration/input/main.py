def countdown(n):
    log = []
    while n:
        # [
        log.append(n)
        n = n - 1
        # ]
    return log


assert countdown(3) == [3, 2, 1]
