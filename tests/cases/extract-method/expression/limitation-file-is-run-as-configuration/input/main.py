settings = {}
execfile("settings.py", settings)
assert settings["total"](1) == 2
# A limitation: after the extraction the new function is a setting too.
assert "total" in settings
