# -*- coding: latin-1 -*-
def greeting(name):
    return "é", (lambda name: name + "é")(name)


assert greeting("x") == ("\xe9", "x\xe9")
