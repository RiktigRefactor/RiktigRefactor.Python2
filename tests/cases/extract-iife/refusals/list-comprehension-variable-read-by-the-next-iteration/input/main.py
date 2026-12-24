def last_of_each(rows):
    price, seen = None, []
    for row in rows:
        seen.append(price)
        total = sum([price for price in row])  # [[price for price in row]]
        seen.append(total)
    return seen


assert last_of_each([[1, 2], [3]]) == [None, 3, 2, 3]
