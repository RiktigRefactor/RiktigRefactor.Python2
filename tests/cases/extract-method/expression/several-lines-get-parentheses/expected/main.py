def moved(price, shipping):
    return (price +  # before tax
        shipping)

def total(price, shipping):
    result = [
        moved(price, shipping)
    ]
    return result[0]


assert total(2, 3) == 5
