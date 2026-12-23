class Old:
    def __init__(self):
        self.items = [1, 2]

    def __len__(self):
        return len(self.items) + 1  # [len(self.items)]


assert len(Old()) == 3
