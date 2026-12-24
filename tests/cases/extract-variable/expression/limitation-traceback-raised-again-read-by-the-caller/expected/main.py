import sys


def total(price):
    try:
        subtotal = price + 1
        return subtotal + None
    except TypeError:
        kind, value, traceback = sys.exc_info()
        raise ValueError, "no price", traceback


def variables_where_it_failed():
    try:
        total(2)
    except ValueError:
        names, traceback = [], sys.exc_info()[2]
        while traceback:
            names.extend(traceback.tb_frame.f_locals)
            traceback = traceback.tb_next
        # A limitation: after the extraction this also has the new variable.
        return names


assert "price" in variables_where_it_failed()
