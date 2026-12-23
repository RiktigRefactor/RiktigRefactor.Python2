def total(rows, rate):
    return sum(row * rate for row in rows)  # [row * rate]


assert total([1, 2], 10) == 30
