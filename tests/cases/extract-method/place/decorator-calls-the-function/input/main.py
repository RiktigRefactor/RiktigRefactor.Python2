def called_at_once(function):
    return function(4)


# The square of four.
@called_at_once
def square(value):
    return value * value  # [value * value]


assert square == 16
