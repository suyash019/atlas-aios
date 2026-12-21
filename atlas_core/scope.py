"""Explicit project selection for reads and single-project writes."""

from dataclasses import dataclass

from .vault import PROJECTS


@dataclass(frozen=True)
class Scope:
    projects: tuple[str, ...]

    def __post_init__(self):
        names = {name.casefold(): name for name in PROJECTS.values()}
        try:
            selected = {names[p.strip().casefold()] for p in self.projects}
        except KeyError as exc:
            raise ValueError(f"Unknown project: {exc.args[0]}") from None
        if not selected:
            raise ValueError("Select at least one project")
        object.__setattr__(self, "projects", tuple(sorted(selected)))

    def writer(self, project):
        if project not in self.projects:
            raise ValueError("Name one write project inside the selected scope")
        return project
