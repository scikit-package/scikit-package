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


def test_create_public_with_local_template(tmp_path, mocker):
    # C1: Run `package create -e <path> public` with an existing local
    # template. Expected: cookiecutter is called with the local template
    # path, not the GitHub URL, and without checking out a release tag.
    mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    subprocess_run = mocker.patch("scikit_package.utils.cookie.subprocess.run")

    _run_cli(["create", "-e", str(tmp_path), "public"])

    actual_cmd = subprocess_run.call_args.args[0]
    expected_cmd = ["cookiecutter", str(tmp_path), "_is_skpkg_update=No"]
    assert actual_cmd == expected_cmd
    assert SKPKG_GITHUB_URL not in actual_cmd


def test_create_public_with_local_template_bad(tmp_path, mocker):
    # C1: Run `package create -e <path> public` with a path that does
    # not exist. Expected: Stop with a message naming the missing path,
    # before cookiecutter is called.
    mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    subprocess_run = mocker.patch("scikit_package.utils.cookie.subprocess.run")
    missing_path = tmp_path / "missing-template"

    with pytest.raises(SystemExit) as excinfo:
        _run_cli(["create", "-e", str(missing_path), "public"])

    actual_error = str(excinfo.value)
    expected_error = (
        f"Couldn't find {missing_path}. Please verify the template path and "
        "try again."
    )
    assert actual_error == expected_error
    subprocess_run.assert_not_called()
