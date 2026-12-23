def moved(value, step):
    return value + step

def adder(step):
    def add(value):
        return moved(value, step)
    return add


assert adder(2)(3) == 5
