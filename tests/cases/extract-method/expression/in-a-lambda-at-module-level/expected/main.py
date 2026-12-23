def moved(amount):
    return amount + amount

double = lambda amount: moved(amount)


assert double(4) == 8
