"""README.md and LICENSE here are links to the files above; a source distribution needs their contents."""

from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version: str, build_data: dict) -> None:
        for name in ("README.md", "LICENSE"):
            link = Path(self.root) / name
            if link.is_symlink():
                del build_data["force_include"][str(link)]
                build_data["force_include"][str(link.resolve())] = name
