def scaled(rows, rate):
    return [(lambda row, rate: row * rate)(row, rate) for row in rows if row]


assert scaled([0, 1, 2], 10) == [10, 20]
