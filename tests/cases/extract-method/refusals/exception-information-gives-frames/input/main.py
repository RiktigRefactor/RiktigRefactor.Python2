import sys


def functions_in_the_traceback():
    names, traceback = [], sys.exc_info()[2]
    while traceback:
        names.append(traceback.tb_frame.f_code.co_name)
        traceback = traceback.tb_next
    return names


def total(price):
    try:
        return price * None + 1  # [price * None]
    except TypeError:
        return functions_in_the_traceback()


assert total(1) == ["total"]
