import sys


def moved(price, count):
    return price * count

def total(price, count):
    return moved(price, count) + 1


def functions_that_failed():
    try:
        total(None, 3)
    except TypeError:
        names, traceback = [], sys.exc_info()[2]
        while traceback:
            names.append(traceback.tb_frame.f_code.co_name)
            traceback = traceback.tb_next
        # A limitation: after the extraction this also has the new function.
        return names


assert total(2, 3) == 7
assert "total" in functions_that_failed()
