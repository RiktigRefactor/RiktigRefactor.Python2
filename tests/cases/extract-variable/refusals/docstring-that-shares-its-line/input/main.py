def f():
    "text"; return 1  # ["text"]


assert f.__doc__ == "text"
