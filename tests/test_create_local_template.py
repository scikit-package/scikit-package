import sys
from argparse import ArgumentParser

import pytest

from scikit_package import scikit_package_app
from scikit_package.cli.create import SKPKG_GITHUB_URL


def _run_cli(argv):
    parser = ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    scikit_package_app.setup_subparsers(subparsers)
    args = parser.parse_args(argv)
    args.func(args)


@pytest.mark.parametrize(
    "subcommand",
    [
        # Run `package create -e <path> <subcommand>` with an existing local
        # template. Expected: cookiecutter is run as a module of the current
        # Python, with the local template path, not the GitHub URL, and
        # without checking out a release tag.
        # C1: public package template, expect the local template is used
        pytest.param("public", id="public"),
        # C2: manuscript template, expect the local template is used
        pytest.param("manuscript", id="manuscript"),
    ],
)
def test_create_with_local_template(tmp_path, mocker, subcommand):
    mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    subprocess_run = mocker.patch("scikit_package.utils.cookie.subprocess.run")

    _run_cli(["create", "-e", str(tmp_path), subcommand])

    actual_cmd = subprocess_run.call_args.args[0]
    expected_cmd = [
        sys.executable,
        "-m",
        "cookiecutter",
        str(tmp_path),
        "_is_skpkg_update=No",
    ]
    assert actual_cmd == expected_cmd
    assert not any(SKPKG_GITHUB_URL in arg for arg in actual_cmd)


def test_create_with_github_template(mocker):
    # C1: run `package create public` without a local template, expect
    #   cookiecutter to be run as a module of the current Python, so that no
    #   cookiecutter executable has to be on the PATH, with the GitHub
    #   template at its latest release tag.
    mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    mocker.patch(
        "scikit_package.utils.cookie.io.get_latest_release_tag",
        return_value="1.2.3",
    )
    mocker.patch("scikit_package.utils.cookie._check_repo_template")
    subprocess_run = mocker.patch("scikit_package.utils.cookie.subprocess.run")

    _run_cli(["create", "public"])

    actual_cmd = subprocess_run.call_args.args[0]
    expected_cmd = [
        sys.executable,
        "-m",
        "cookiecutter",
        SKPKG_GITHUB_URL,
        "--checkout",
        "1.2.3",
        "_is_skpkg_update=No",
    ]
    assert actual_cmd == expected_cmd


@pytest.mark.parametrize(
    "subcommand",
    [
        # Run `package create -e <path> <subcommand>` with a path that does
        # not exist. Expected: Stop with a message naming the missing path,
        # before cookiecutter is called.
        # C1: public package template, expect SystemExit
        pytest.param("public", id="public-missing-path"),
        # C2: manuscript template, expect SystemExit
        pytest.param("manuscript", id="manuscript-missing-path"),
    ],
)
def test_create_with_local_template_bad(tmp_path, mocker, subcommand):
    mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    subprocess_run = mocker.patch("scikit_package.utils.cookie.subprocess.run")
    missing_path = tmp_path / "missing-template"

    with pytest.raises(SystemExit) as excinfo:
        _run_cli(["create", "-e", str(missing_path), subcommand])

    actual_error = str(excinfo.value)
    expected_error = (
        f"Couldn't find {missing_path}. Please verify the template path and "
        "try again."
    )
    assert actual_error == expected_error
    subprocess_run.assert_not_called()
