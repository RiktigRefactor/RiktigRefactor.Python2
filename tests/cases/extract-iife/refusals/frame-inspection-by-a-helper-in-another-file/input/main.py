from template import filled


def greeting(name):
    count = len(name)
    return filled("%(name)s has %(count)d letters").upper()  # [filled("%(name)s has %(count)d letters")]


assert greeting("abc") == "ABC HAS 3 LETTERS"
