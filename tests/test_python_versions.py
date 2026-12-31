import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from cookiecutter.main import cookiecutter

REPO_ROOT = Path(__file__).resolve().parents[1]
template_file = REPO_ROOT / "cookiecutter.json"
# The cases of this file are built from the template, so the file cannot be
# read without it, for example in the source archive.
if not template_file.is_file():
    pytest.skip(
        "These tests need the template of the scikit-package repository, "
        "which is not installed with the package. Please run them in a "
        "clone of the repository.",
        allow_module_level=True,
    )
template_defaults = json.loads(template_file.read_text(encoding="utf-8"))
default_min_python_version = template_defaults[
    "minimum_supported_python_version"
]
default_max_python_version = template_defaults[
    "maximum_supported_python_version"
]


def _read_python_versions(pyproject_file):
    """Return requires-python and the Python versions in the
    classifiers."""
    project = tomllib.loads(pyproject_file.read_text(encoding="utf-8"))[
        "project"
    ]
    prefix = "Programming Language :: Python :: 3."
    classifier_versions = [
        classifier.removeprefix("Programming Language :: Python :: ")
        for classifier in project["classifiers"]
        if classifier.startswith(prefix)
    ]
    return project["requires-python"], classifier_versions


def _read_black_target_versions(pyproject_file):
    """Return the Python versions that black formats the code for."""
    tools = tomllib.loads(pyproject_file.read_text(encoding="utf-8"))["tool"]
    return tools["black"]["target-version"]


def _expected_python_versions():
    """Return requires-python and the classifier versions that the
    template defaults stand for."""
    min_minor = int(default_min_python_version.split(".")[1])
    max_minor = int(default_max_python_version.split(".")[1])
    requires_python = f">={default_min_python_version}, <3.{max_minor + 1}"
    versions = [f"3.{minor}" for minor in range(min_minor, max_minor + 1)]
    return requires_python, versions


def test_default_python_versions_agree(post_gen_project):
    # C1: the default Python versions in cookiecutter.json, expect the
    #   same versions in the generation hook, which uses them to tell the
    #   user when other versions were entered.
    actual_hook_versions = (
        post_gen_project.DEFAULT_MIN_PYTHON_VERSION,
        post_gen_project.DEFAULT_MAX_PYTHON_VERSION,
    )
    expected_hook_versions = (
        default_min_python_version,
        default_max_python_version,
    )
    assert actual_hook_versions == expected_hook_versions

    # Expect scikit-package itself to support the versions that it gives
    # to new packages by default.
    actual_python_versions = _read_python_versions(
        REPO_ROOT / "pyproject.toml"
    )
    assert actual_python_versions == _expected_python_versions()
    # Expect black to format scikit-package for the oldest of them.
    actual_black_versions = _read_black_target_versions(
        REPO_ROOT / "pyproject.toml"
    )
    expected_black_versions = [
        "py" + default_min_python_version.replace(".", "")
    ]
    assert actual_black_versions == expected_black_versions


def test_generated_package_supports_default_python_versions(tmp_path):
    # C1: generate a package with the default answers, expect
    #   requires-python and the classifiers in its pyproject.toml to cover
    #   the default Python versions.
    project = Path(
        cookiecutter(
            str(REPO_ROOT),
            no_input=True,
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
        )
    )
    actual_python_versions = _read_python_versions(project / "pyproject.toml")
    assert actual_python_versions == _expected_python_versions()


@pytest.mark.parametrize(
    "extra_context, expected_black_versions",
    [
        # Generate a package and read the Python versions that black
        # formats its code for. Black can only check code for a version
        # up to the one it runs on, so the oldest supported version is
        # the one that every contributor can use.
        # C1: the default Python versions, expect the default minimum
        #   version only.
        pytest.param(
            {},
            ["py" + default_min_python_version.replace(".", "")],
            id="default-versions",
        ),
        # C2: other Python versions entered by the user, expect the
        #   minimum version that was entered only.
        pytest.param(
            {
                "minimum_supported_python_version": "3.11",
                "maximum_supported_python_version": "3.12",
            },
            ["py311"],
            id="other-versions",
        ),
    ],
)
def test_generated_package_black_target_versions(
    extra_context, expected_black_versions, tmp_path
):
    project = Path(
        cookiecutter(
            str(REPO_ROOT),
            no_input=True,
            extra_context=extra_context,
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
        )
    )
    actual_black_versions = _read_black_target_versions(
        project / "pyproject.toml"
    )
    assert actual_black_versions == expected_black_versions


def test_update_moves_package_to_default_python_versions(tmp_path, mocker):
    # C1: update a package that was created for other Python versions and
    #   press Enter at every prompt, expect the updated package to support
    #   the default Python versions and to keep the other saved settings.
    old_project = Path(
        cookiecutter(
            str(REPO_ROOT),
            no_input=True,
            extra_context={
                "project_name": "my-package",
                "project_short_description": "My own description.",
                "minimum_supported_python_version": "3.11",
                "maximum_supported_python_version": "3.12",
            },
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
        )
    )
    # Do not read the configuration file of the person running the tests.
    mocker.patch.dict(
        "os.environ", {"SKPKG_CONFIG_FILE": str(tmp_path / "no-skpkgrc")}
    )
    # Run `package update -e <path>`.
    update = (
        "import sys;"
        "from scikit_package.scikit_package_app import main;"
        "sys.argv = ['package', 'update', '-e', sys.argv[1]];"
        "main()"
    )
    subprocess.run(
        [sys.executable, "-c", update, str(REPO_ROOT)],
        cwd=old_project,
        input="\n" * 30,
        text=True,
        capture_output=True,
        check=True,
    )
    updated_project = old_project / "my-package"

    actual_python_versions = _read_python_versions(
        updated_project / "pyproject.toml"
    )
    assert actual_python_versions == _expected_python_versions()
    actual_description = tomllib.loads(
        (updated_project / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]["description"]
    assert actual_description == "My own description."
