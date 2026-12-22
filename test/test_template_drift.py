"""Flag templates that drift from their counterparts in this code base.

Each template is rendered with pyprefab's own project values and compared to the library file
at the same path. The accepted differences are stored as snapshots, so a test fails only when
those differences change (for example, a fix applied to a library file but not its template).

To resolve a failure, either update the template or, if the difference is intentional, accept it
with ``uv run pytest test/test_template_drift.py --snapshot-update``.
"""

import difflib
import re
from pathlib import Path

import pytest

from pyprefab.cli import render_templates

ROOT = Path(__file__).parents[1]
TEMPLATES = ROOT / "src" / "pyprefab" / "templates"

# prose that is specific to each project, so it isn't compared
EXPECTED_TO_DIFFER = {
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "README.md",
    "docs/source/index.rst",
}

# uv versions are checked by test_template_uv_versions, so hide them to avoid failing on every uv release
UV_VERSION = re.compile(r'(required-version = "[=>]=|uv-pre-commit\n(?:[ \t]*#.*\n)*[ \t]*rev: )[\d.]+')


def _output_path(template: Path) -> str:
    """Return the path of the file that a template generates for the pyprefab package."""
    path = template.relative_to(TEMPLATES).as_posix()
    return path.replace("{{ package_name }}", "pyprefab").removesuffix(".j2")


OUTPUT_PATHS = sorted(_output_path(path) for path in TEMPLATES.rglob("*") if path.is_file() and path.suffix != ".pyc")
COMPARED = [path for path in OUTPUT_PATHS if (ROOT / path).is_file() and path not in EXPECTED_TO_DIFFER]


@pytest.fixture(scope="module")
def rendered(tmp_path_factory) -> Path:
    """Render the templates using pyprefab's own project values."""
    target_dir = tmp_path_factory.mktemp("drift")
    context = {
        "author": "Becky Sweger",
        "current_year": 2025,
        "description": "Python application template for personal use",
        "docs": True,
        "package_name": "pyprefab",
    }
    render_templates(context, TEMPLATES, target_dir)
    return target_dir


def _lines(path: Path) -> list[str]:
    return UV_VERSION.sub(r"\g<1>X", path.read_text(encoding="utf-8")).splitlines()


@pytest.mark.parametrize("path", COMPARED)
def test_template_drift(rendered, snapshot, path):
    """Differences between a library file (-) and its template (+) match the accepted ones."""
    diff = difflib.unified_diff(_lines(ROOT / path), _lines(rendered / path), n=0, lineterm="")
    # drop file headers and line numbers, so that unrelated edits don't change the snapshot
    changes = ["@@" if line.startswith("@@") else line for line in list(diff)[2:]]
    assert "\n".join(changes) == snapshot


def test_unpaired_files(snapshot):
    """A new or renamed file that has no counterpart is flagged."""
    workflows = {path.relative_to(ROOT).as_posix() for path in (ROOT / ".github").rglob("*.yaml")}
    assert {
        "templates_without_library_file": [path for path in OUTPUT_PATHS if not (ROOT / path).is_file()],
        "github_files_without_template": sorted(workflows - set(OUTPUT_PATHS)),
    } == snapshot
