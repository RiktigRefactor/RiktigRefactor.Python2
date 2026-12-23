def greeting(name):
    return "hé " + name  # ["hé " + name]


assert greeting("x") == "h\xc3\xa9 x"
