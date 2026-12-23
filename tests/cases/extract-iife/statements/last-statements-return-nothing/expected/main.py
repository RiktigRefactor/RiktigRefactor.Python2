def record(log, a):
    log.append("start")
    def _extracted1(log, a):
        log.append(a)
        log.append("end")
    _extracted1(log, a)


log = []
record(log, 1)
assert log == ["start", 1, "end"]
