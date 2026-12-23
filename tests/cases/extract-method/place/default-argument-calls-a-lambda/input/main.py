def run(value=(lambda number: number + 1)(2)):  # [number + 1]
    return value


assert run() == 3
