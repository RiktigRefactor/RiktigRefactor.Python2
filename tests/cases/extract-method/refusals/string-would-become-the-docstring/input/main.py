def documented(log):
    """Explains."""
    # [
    "Not a docstring."
    log.append(1)
    # ]
    return log


assert documented([]) == [1]
