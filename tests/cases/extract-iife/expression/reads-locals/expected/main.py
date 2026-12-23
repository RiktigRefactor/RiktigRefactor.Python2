def total_cost(price, qty, shipping):
    subtotal = price * qty
    return (lambda subtotal, shipping: subtotal + shipping)(subtotal, shipping)


assert total_cost(2, 3, 4) == 10
