def run(decorate):
    @decorate  # [decorate]
    def one():
        return 1
    return one


assert run(str).startswith("<function one")
