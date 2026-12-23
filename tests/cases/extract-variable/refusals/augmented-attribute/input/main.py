class Counter(object):
    total = 1

    def reset(self):
        self.total = 100
        return 1


def f(counter):
    counter.total += counter.reset()  # [counter.reset()]


counter = Counter()
f(counter)
assert counter.total == 2
