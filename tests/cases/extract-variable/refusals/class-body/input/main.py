class A(object):
    total = abs(-3) + 1  # [abs(-3)]


assert not hasattr(A, "extracted")
