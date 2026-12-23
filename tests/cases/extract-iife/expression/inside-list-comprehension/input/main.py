def scaled(rows, rate):
    return [row * rate for row in rows if row]  # [row * rate]


assert scaled([0, 1, 2], 10) == [10, 20]
