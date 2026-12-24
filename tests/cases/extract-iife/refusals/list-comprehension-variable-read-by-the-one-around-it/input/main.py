def tables(rows):
    return [(sum([row for row in row]), row) for row in rows]  # [[row for row in row]]


assert tables([[1, 2]]) == [(3, 2)]
