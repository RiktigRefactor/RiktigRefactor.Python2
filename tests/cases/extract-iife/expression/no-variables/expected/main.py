def pi_digits():
    return (lambda: round(3.14159, 2))() * 100


assert pi_digits() == 314
