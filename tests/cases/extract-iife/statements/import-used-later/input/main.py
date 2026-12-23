def joined(parts):
    # [
    import os.path
    # ]
    return os.path.join(*parts) == os.sep.join(parts)


assert joined(["a", "b"])
