def adder(amount):
    return lambda value: value + amount  # [value + amount]


assert adder(5)(1) == 6
