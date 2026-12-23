import order

try:
    from order import fast_total
except ImportError:
    fast_total = None

assert order.total(1) == 2
assert fast_total is None
