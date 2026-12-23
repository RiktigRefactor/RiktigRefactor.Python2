import inspect


def variables_of_caller():
    return sorted(inspect.currentframe().f_back.f_locals)
