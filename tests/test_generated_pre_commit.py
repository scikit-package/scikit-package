import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from cookiecutter.main import cookiecutter

REPO_ROOT = Path(__file__).resolve().parents[1]
# Every test in this file generates a package from the template.
pytestmark = pytest.mark.needs_repository


def _run_generated_pre_commit(name, tmp_path, mocker):
    """Generate a local package and run its real pre-commit hooks.

    Return the exit code, captured output, and changed file paths.
    """
    # Run every hook even when the caller has set SKIP.
    environment = mocker.patch.dict("os.environ")
    environment.pop("SKIP", None)
    expected_username = "release-user"

    project = Path(
        cookiecutter(
            str(REPO_ROOT),
            no_input=True,
            extra_context={
                "project_name": name,
                "authorized_maintainer_github_username": expected_username,
            },
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
        )
    )
    # The workflow files come with the template.
    assert (project / ".github/workflows/check-news-item.yml").is_file()

    # Expected: The supplied authorized username is written to the existing
    # maintainer_github_username workflow input.
    workflow = yaml.safe_load(
        (
            project / ".github/workflows/build-wheel-release-upload.yml"
        ).read_text()
    )
    actual_usernames = {
        job["with"]["maintainer_github_username"]
        for job in workflow["jobs"].values()
        if "maintainer_github_username" in job.get("with", {})
    }
    expected_usernames = {expected_username}
    assert actual_usernames == expected_usernames

    subprocess.run(
        ["git", "init", "-b", "pre-commit-test"], cwd=project, check=True
    )
    subprocess.run(["git", "add", "--all"], cwd=project, check=True)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pre_commit",
            "run",
            "--all-files",
            "--show-diff-on-failure",
            "--color",
            "never",
        ],
        cwd=project,
        capture_output=True,
        text=True,
    )
    output = result.stdout + result.stderr
    changed_files = subprocess.check_output(
        ["git", "diff", "--name-only"], cwd=project, text=True
    ).splitlines()

    return result.returncode, output, changed_files


@pytest.mark.parametrize(
    "name",
    [
        # C1: Generate a non-namespace package without a hyphen.
        # Expected: Preserve the release username in the workflow and pass
        # pre-commit without changing any files.
        pytest.param("mypackage", id="plain-package"),
        # C2: Generate a non-namespace package with a hyphen.
        # Expected: Preserve the release username in the workflow and pass
        # pre-commit without changing any files.
        pytest.param("my-package", id="hyphenated-package"),
        # C3: Generate a namespace package without a hyphen.
        # Expected: Preserve the release username in the workflow and pass
        # pre-commit without changing any files.
        pytest.param("thisis.mypackage", id="namespace-package"),
        # C4: Generate a namespace package with a hyphen in the package name.
        # Expected: Preserve the release username in the workflow and pass
        # pre-commit without changing any files.
        pytest.param("thisis.my-package", id="namespace-hyphenated-package"),
    ],
)
def test_generated_package_passes_pre_commit(name, tmp_path, mocker):
    actual_returncode, actual_output, actual_changed_files = (
        _run_generated_pre_commit(name, tmp_path, mocker)
    )
    expected_returncode = 0
    expected_changed_files = []

    assert actual_returncode == expected_returncode, actual_output
    assert actual_changed_files == expected_changed_files, actual_output


def test_long_package_name_triggers_black_rewrite(tmp_path, mocker):
    # C1: Generate a package with a long, hyphenated namespace and name.
    # Expected: Preserve the release username in the workflow; only Black
    # fails and rewrites docs/source/conf.py.
    actual_returncode, actual_output, actual_changed_files = (
        _run_generated_pre_commit(
            "this-is-my-package.with-a-long-name", tmp_path, mocker
        )
    )
    actual_failed_hooks = re.findall(
        r"^- hook id: (.+)$", actual_output, re.MULTILINE
    )
    actual_reports_rewrite = (
        "files were modified by this hook" in actual_output
    )
    expected_returncode = 1
    expected_failed_hooks = ["black"]
    expected_reports_rewrite = True
    expected_changed_files = ["docs/source/conf.py"]

    assert actual_returncode == expected_returncode, actual_output
    assert actual_failed_hooks == expected_failed_hooks, actual_output
    assert actual_reports_rewrite == expected_reports_rewrite, actual_output
    assert actual_changed_files == expected_changed_files, actual_output
