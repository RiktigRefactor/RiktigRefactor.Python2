def total(rows):
    return sum((lambda rows: (row * 2 for row in rows))(rows))


assert total([1, 2]) == 6
