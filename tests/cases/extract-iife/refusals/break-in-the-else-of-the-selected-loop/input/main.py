def last_row(rows):
    for row in rows:
        # [
        for price in row:
            if price > 9:
                break
        else:
            break
        # ]
    return row


assert last_row([[10], [1], [2]]) == [1]
