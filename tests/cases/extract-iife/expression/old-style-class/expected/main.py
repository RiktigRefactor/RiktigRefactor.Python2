class Old:
    def __init__(self):
        self.items = [1, 2]

    def __len__(self):
        return (lambda self: len(self.items))(self) + 1


assert len(Old()) == 3
