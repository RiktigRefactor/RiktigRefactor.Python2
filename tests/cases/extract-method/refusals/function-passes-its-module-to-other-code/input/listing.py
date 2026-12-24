def names(module):
    return [name for name in dir(module) if name[0] != "_"]
