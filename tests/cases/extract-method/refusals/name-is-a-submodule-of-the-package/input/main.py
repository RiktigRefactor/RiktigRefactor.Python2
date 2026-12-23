import shop
import importlib

importlib.import_module("shop." + "".join(["pri", "ces"]))
assert shop.total(1) == 2
