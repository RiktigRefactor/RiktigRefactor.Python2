def apply():
    import main
    import sys
    for module in (main, sys.modules["__main__"]):
        module.price = None
