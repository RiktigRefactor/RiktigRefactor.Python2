globals_of_settings, settings = {}, {}
execfile("settings.py", globals_of_settings, settings)
assert settings["RATE"] == 2
# A limitation: after the extraction, calling total fails, since its globals have no new function.
globals_of_settings.update(settings)
assert settings["total"](1) == 2
