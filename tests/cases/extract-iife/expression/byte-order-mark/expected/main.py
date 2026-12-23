def greeting(name):
    return (lambda name: "hé " + name)(name)


assert greeting("x") == "h\xc3\xa9 x"
