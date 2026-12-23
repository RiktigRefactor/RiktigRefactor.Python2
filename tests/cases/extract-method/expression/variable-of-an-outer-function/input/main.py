def adder(step):
    def add(value):
        return value + step  # [value + step]
    return add


assert adder(2)(3) == 5
