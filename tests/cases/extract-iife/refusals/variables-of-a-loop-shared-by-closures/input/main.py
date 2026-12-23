def run():
    functions = []
    for i in range(3):
        # [
        j = i * 2
        functions.append(lambda: j)
        # ]
    return [function() for function in functions]


assert run() == [4, 4, 4]
