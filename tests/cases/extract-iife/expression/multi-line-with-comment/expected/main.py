def area(width, height):
    return (
        (lambda width, height: width  # in metres
        * height)(width, height)
    )


assert area(3, 4) == 12
