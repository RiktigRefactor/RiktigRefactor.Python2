def documented(log):
    """Explains."""
    def _extracted1(log):
        "Not a docstring."
        log.append(1)
    _extracted1(log)
    return log


assert documented.__doc__ == "Explains."
assert documented([]) == [1]
