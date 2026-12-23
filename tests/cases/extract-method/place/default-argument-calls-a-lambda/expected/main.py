def moved(number):
    return number + 1

def run(value=(lambda number: moved(number))(2)):
    return value


assert run() == 3
