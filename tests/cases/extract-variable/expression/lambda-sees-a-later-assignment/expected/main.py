def f():
    count = 1
    extracted = lambda: count
    show = [abs(5), extracted]
    count = 2
    return show[1]()


assert f() == 2
