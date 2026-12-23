text = """
# not a comment"""
def moved(value):
    return value * 2

def double(value):
    return moved(value)


assert double(2) == 4
assert text == "\n# not a comment"
