def run(items):
    rate = 1
    # [
    scaled = (item * rate for item in items)
    # ]
    rate = 10
    return list(scaled)


assert run([1, 2]) == [10, 20]
