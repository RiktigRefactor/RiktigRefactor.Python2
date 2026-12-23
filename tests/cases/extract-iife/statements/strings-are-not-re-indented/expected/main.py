def text(name):
    def _extracted1(name):
        result = """Dear
  %s,
""" % (
            name)
        return result
    result = _extracted1(name)
    return result


assert text("Ana") == "Dear\n  Ana,\n"
