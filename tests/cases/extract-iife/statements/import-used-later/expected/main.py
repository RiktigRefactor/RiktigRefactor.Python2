def joined(parts):
    def _extracted1():
        import os.path
        return os
    os = _extracted1()
    return os.path.join(*parts) == os.sep.join(parts)


assert joined(["a", "b"])
