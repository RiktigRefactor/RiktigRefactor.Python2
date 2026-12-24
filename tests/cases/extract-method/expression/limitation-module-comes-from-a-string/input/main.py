__import__("order")
import order

assert order.total(1) == 2
# A limitation: after the extraction this also lists the new function.
assert "total" in __import__("or" + "der").__dict__
