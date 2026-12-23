# -*- coding: latin-1 -*-
def greeting(name):
    return "é", name + "é"  # [name + "é"]


assert greeting("x") == ("\xe9", "x\xe9")
