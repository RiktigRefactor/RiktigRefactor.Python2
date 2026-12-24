def limits():
    return (lambda: (1000, 2))()


assert limits() is limits()
