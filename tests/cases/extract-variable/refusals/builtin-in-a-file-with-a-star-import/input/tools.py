import sys
import tools

__all__ = ["len", "tools"]
len = len


def replace():
    sys.modules["__main__"].len = None
