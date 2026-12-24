import tools

__all__ = ["len", "tools"]
len = len


def replace():
    import __main__
    __main__.len = None
