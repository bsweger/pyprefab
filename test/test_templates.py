"""Snapshot tests for pyprefab templates."""

import re
import subprocess
import tomllib  # type: ignore
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def test_pyproject_docs(cli_output, snapshot):
    """pyproject.toml contents are correct for project with docs."""
    package_path, _ = cli_output
    with open(package_path / "pyproject.toml", "rb") as f:
        pyproject = tomllib.load(f)
    assert pyproject.get("dependency-groups", {}).get("docs")
    assert pyproject == snapshot


@pytest.mark.parametrize(
    "meta_file",
    [
        "CHANGELOG.md",
        "CONTRIBUTING.md",
        "README.md",
    ],
)
def test_meta_files(cli_output, snapshot, meta_file):
    """Location and contents of CHANGELOG.md are correct."""
    package_path, _ = cli_output

    with open(package_path / meta_file, "r", encoding="utf-8") as f:
        file_contents = f.read()
    assert file_contents == snapshot


@pytest.mark.parametrize(
    "docs_file",
    [
        "conf.py",
        "index.rst",
        "CHANGELOG.md",
        "CONTRIBUTING.md",
        "readme.md",
        "usage.md",
    ],
)
def test_docs_dir(cli_output, snapshot, docs_file):
    """Documentation contents are correct."""
    package_path, _ = cli_output
    with open(package_path / "docs" / "source" / docs_file, "r", encoding="utf-8") as f:
        file = f.read()
    assert file == snapshot


def test_pyproject_no_docs(cli_output_no_docs, snapshot):
    """pyproject.toml contents are correct for project without docs."""
    package_path, _ = cli_output_no_docs
    with open(package_path / "pyproject.toml", "rb") as f:
        pyproject = tomllib.load(f)
    assert pyproject.get("dependency-groups", {}).get("docs") is None
    assert pyproject == snapshot


@pytest.mark.parametrize(
    "src_file",
    [
        "__init__.py",
        "app.py",
        "logger.py",
    ],
)
def test_src_dir(cli_output, snapshot, src_file):
    """Template files in src/ rendered correctly."""
    package_path, _ = cli_output
    with open(package_path / "src" / "transporter_logs" / src_file, "r", encoding="utf-8") as f:
        file = f.read()
    assert file == snapshot


@pytest.mark.parametrize(
    "gh_workflow_file",
    [
        "ci.yaml",
        "publish-pypi.yaml",
    ],
)
def test_gh_workflows(cli_output, snapshot, gh_workflow_file):
    """Github workflow templates rendered correctly."""
    package_path, _ = cli_output
    with open(package_path / ".github" / "workflows" / gh_workflow_file, "r", encoding="utf-8") as f:
        file = f.read()
    assert file == snapshot


def _required_version(pyproject: Path) -> str:
    with open(pyproject, "rb") as f:
        return tomllib.load(f)["tool"]["uv"]["required-version"]


def test_template_uv_versions(cli_output):
    """Template's min uv version matches project pin; its hook rev is no older."""
    package_path, _ = cli_output
    version = _required_version(ROOT / "pyproject.toml").removeprefix("==")

    assert _required_version(package_path / "pyproject.toml") == f">={version}"

    pre_commit = (package_path / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    match = re.search(r"uv-pre-commit\n(?:\s*#.*\n)*\s*rev: (\S+)", pre_commit)
    assert match, "uv-pre-commit hook not found"

    def as_tuple(v: str) -> tuple[int, ...]:
        return tuple(int(part) for part in v.split("."))

    # pre-commit autoupdate can move the hook ahead of the minimum, but it must not fall behind
    assert as_tuple(match.group(1)) >= as_tuple(version)


def test_gh_workflows_lint(cli_output):
    """Generated GitHub workflows pass actionlint."""
    package_path, _ = cli_output
    workflows = sorted((package_path / ".github" / "workflows").glob("*.yaml"))
    result = subprocess.run(["actionlint", *workflows], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout
