def run():
    functions = []
    for i in range(3):
        functions.append(lambda: i)  # [functions.append(lambda: i)]
    return [function() for function in functions]


assert run() == [2, 2, 2]
