class Swallow(object):
    def __enter__(self):
        pass

    def __exit__(self, *exception):
        return True


def run(text):
    stage = "start"
    with Swallow():
        # [
        stage = "parsing"
        int(text)
        # ]
    return stage


assert run("x") == "parsing"
