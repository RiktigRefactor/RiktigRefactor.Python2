def run(text):
    stage = "start"
    try:
        # [
        stage = "parsing"
        number = int(text)
        # ]
    except ValueError:
        return stage
    return number


assert run("x") == "parsing"
