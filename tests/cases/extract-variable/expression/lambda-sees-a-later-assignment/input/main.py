def f():
    count = 1
    show = [abs(5), lambda: count]  # [lambda: count]
    count = 2
    return show[1]()


assert f() == 2
