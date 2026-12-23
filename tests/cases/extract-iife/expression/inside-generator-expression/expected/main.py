def total(rows, rate):
    return sum((lambda row, rate: row * rate)(row, rate) for row in rows)


assert total([1, 2], 10) == 30
