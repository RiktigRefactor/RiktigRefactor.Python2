import sys


def total(price, count):
    subtotal = price * count
    return subtotal + 1


def variables_where_it_failed():
    try:
        total("2", 3)
    except TypeError:
        traceback = sys.exc_info()[2]
        while traceback.tb_next:
            traceback = traceback.tb_next
        # A limitation: after the extraction this also has the new variable.
        return traceback.tb_frame.f_locals


assert total(2, 3) == 7
assert variables_where_it_failed()["price"] == "2"
