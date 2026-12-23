def invoice(subtotal, rate):
    tax = subtotal * rate  # [subtotal * rate]
    return subtotal + tax


assert invoice(100, 2) == 300
