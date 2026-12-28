"Read permanent references to numbered records retired from the active tree."

import re

from tests.architecture.boundaries import WORKSPACE_ROOT


def historical_records(directory: str) -> list[str]:
    """Return the original filenames, retaining duplicates for collision checks."""
    index = (WORKSPACE_ROOT / directory / "README.md").read_text(encoding="utf-8")
    links = re.findall(
        r"\[(?:ADR )?(\d{4})[^\]]*\]"
        rf"\(https://github\.com/Blandskron/agnara/blob/[0-9a-f]{{40}}/{re.escape(directory)}/"
        r"(\d{4}-[a-z0-9-]+\.md)\)",
        index,
    )
    for number, filename in links:
        assert number == filename[:4], f"{directory} links {number} to {filename}"
    return [filename for _, filename in links]
