def close_all(files, log):
    log.append("closing")
    if files:
        def _extracted1(files, log):
            for item in files:
                try:
                    item.close()
                except AttributeError, error:
                    log.append(str(error))
        _extracted1(files, log)


log = []
close_all([1], log)
assert log == ["closing", "'int' object has no attribute 'close'"]
