def total(rows):
    return sum(row * 2 for row in rows)  # [row * 2 for row in rows]


assert total([1, 2]) == 6
