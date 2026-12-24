import inspect


def names_of_caller():
    return sorted(inspect.stack()[1][0].f_locals)
