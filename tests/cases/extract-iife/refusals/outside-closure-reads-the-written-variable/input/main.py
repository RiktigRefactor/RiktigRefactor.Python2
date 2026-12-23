def run():
    a = 1
    get = lambda: a
    # [
    a = 2
    # ]
    return get()


assert run() == 2
