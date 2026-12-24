import report


def greeting(name):
    count = len(name)
    return report.shout("%(name)s has %(count)d letters") + "!"  # [report.shout("%(name)s has %(count)d letters")]


assert greeting("abc") == "ABC HAS 3 LETTERS!"
