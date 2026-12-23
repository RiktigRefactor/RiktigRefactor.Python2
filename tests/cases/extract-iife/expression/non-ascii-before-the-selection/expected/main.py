# coding: utf-8
def greeting(name):
    return u"é𝄞", (lambda name: name + "!")(name)


assert greeting("x") == (u"\xe9\U0001d11e", "x!")
