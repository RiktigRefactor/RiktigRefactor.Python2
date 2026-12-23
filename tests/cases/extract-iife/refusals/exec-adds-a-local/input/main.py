def run():
    exec "hidden = 2"
    return hidden + 1  # [hidden + 1]


assert run() == 3
