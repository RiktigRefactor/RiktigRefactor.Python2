def close_all(files, log):
    log.append("closing")
    if files:
        # [
        for item in files:
            try:
                item.close()
            except AttributeError, error:
                log.append(str(error))
        # ]


log = []
close_all([1], log)
assert log == ["closing", "'int' object has no attribute 'close'"]
