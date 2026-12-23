text = """
# not a comment"""
def double(value):
    return value * 2  # [value * 2]


assert double(2) == 4
assert text == "\n# not a comment"
