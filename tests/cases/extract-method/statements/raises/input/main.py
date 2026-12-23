def check(value):
    # [
    if value < 0:
        raise ValueError(value)
    # ]
    return value


try:
    check(-1)
except ValueError as error:
    assert error.args == (-1,)
else:
    assert False
assert check(1) == 1
