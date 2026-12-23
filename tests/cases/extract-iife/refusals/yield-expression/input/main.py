def echo(log):
    log.append((yield 1) + 1)  # [(yield 1) + 1]


log = []
generator = echo(log)
generator.next()
try:
    generator.send(4)
except StopIteration:
    pass
assert log == [5]
