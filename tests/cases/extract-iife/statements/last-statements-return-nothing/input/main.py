def record(log, a):
    log.append("start")
    # [
    log.append(a)
    log.append("end")
    # ]


log = []
record(log, 1)
assert log == ["start", 1, "end"]
