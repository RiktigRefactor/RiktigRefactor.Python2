def adder(amount):
    return lambda value: (lambda value, amount: value + amount)(value, amount)


assert adder(5)(1) == 6
