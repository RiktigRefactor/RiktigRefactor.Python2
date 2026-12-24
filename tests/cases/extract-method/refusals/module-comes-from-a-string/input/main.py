__import__("order")
import order

assert order.total(1) == 2
assert [name for name in __import__("or" + "der").__dict__ if name[0] != "_"] == ["total"]
