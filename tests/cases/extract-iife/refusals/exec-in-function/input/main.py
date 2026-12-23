def run(a):
    exec "a = 2"
    return a + 1  # [a + 1]


assert run(1) == 3
