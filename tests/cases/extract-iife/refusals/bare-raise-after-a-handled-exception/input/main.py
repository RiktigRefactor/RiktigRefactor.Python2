def run():
    try:
        raise KeyError(1)
    except KeyError:
        # [
        try:
            int("x")
        except ValueError:
            pass
        # ]
        raise


try:
    run()
except ValueError:
    pass
