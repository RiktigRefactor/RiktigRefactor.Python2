def called_at_once(function):
    return function(4)


def moved(value):
    return value * value

# The square of four.
@called_at_once
def square(value):
    return moved(value)


assert square == 16
