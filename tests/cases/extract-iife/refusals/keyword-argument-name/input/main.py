def run(value):
    return dict(value=value)  # [value]


assert run(1) == {"value": 1}
