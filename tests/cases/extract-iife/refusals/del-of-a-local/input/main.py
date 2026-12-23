def run(a):
    # [
    del a
    # ]
    try:
        return a
    except NameError:
        return "gone"


assert run(1) == "gone"
