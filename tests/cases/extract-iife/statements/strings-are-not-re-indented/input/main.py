def text(name):
    # [
    result = """Dear
  %s,
""" % (
        name)
    # ]
    return result


assert text("Ana") == "Dear\n  Ana,\n"
