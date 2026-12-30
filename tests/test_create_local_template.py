import json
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
    # No settings are saved in the current directory.
    mocker.patch(
        "scikit_package.utils.cookie.io.proj_config_file",
        tmp_path / "no-cookiecutter.json",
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


def test_update_with_local_template(tmp_path, mocker):
    # C1: run `package update -e <path>` in a package without saved
    #   settings, expect cookiecutter to be run in update mode with the
    #   local template path, not the GitHub URL, and without checking out
    #   a release tag.
    mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    mocker.patch(
        "scikit_package.utils.cookie.io.proj_config_file",
        tmp_path / "no-cookiecutter.json",
    )
    subprocess_run = mocker.patch("scikit_package.utils.cookie.subprocess.run")

    _run_cli(["update", "-e", str(tmp_path)])

    actual_cmd = subprocess_run.call_args.args[0]
    expected_cmd = [
        sys.executable,
        "-m",
        "cookiecutter",
        str(tmp_path),
        "_is_skpkg_update=Yes",
    ]
    assert actual_cmd == expected_cmd


def test_update_with_github_template(mocker):
    # C1: run `package update` without a local template, expect
    #   cookiecutter to be run in update mode with the GitHub template at
    #   its latest release tag.
    mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    mocker.patch(
        "scikit_package.utils.cookie.io.get_latest_release_tag",
        return_value="1.2.3",
    )
    mocker.patch("scikit_package.utils.cookie._check_repo_template")
    subprocess_run = mocker.patch("scikit_package.utils.cookie.subprocess.run")

    _run_cli(["update"])

    actual_cmd = subprocess_run.call_args.args[0]
    expected_cmd = [
        sys.executable,
        "-m",
        "cookiecutter",
        SKPKG_GITHUB_URL,
        "--checkout",
        "1.2.3",
        "_is_skpkg_update=Yes",
    ]
    assert actual_cmd == expected_cmd


@pytest.mark.parametrize(
    "template_settings, saved_settings, expected_error",
    [
        # Run `package update -e <path>` in a package that has saved
        # settings in its cookiecutter.json. The settings are checked
        # against the cookiecutter.json of the local template.
        # C1: saved settings in the format of the template, expect
        #   cookiecutter to be run.
        pytest.param(
            {"_skpkg_schema_version": "0.0.1", "authors": "A, a@b.org"},
            {"_skpkg_schema_version": "0.0.1", "authors": "Zoe, z@b.org"},
            None,
            id="settings-match-template",
        ),
        # C2: saved settings with a field that the template no longer
        #   has, expect a message that names the field, before
        #   cookiecutter is called.
        pytest.param(
            {"_skpkg_schema_version": "0.0.1", "authors": "A, a@b.org"},
            {"maintainer_name": "Zoe"},
            "Error: cookiecutter.json contains unsupported fields: "
            "maintainer_name. Update these settings to the current format "
            "before continuing.",
            id="settings-in-old-format",
        ),
        # C3: a template folder without a cookiecutter.json, expect a
        #   message that says so, before cookiecutter is called.
        pytest.param(
            None,
            {"_skpkg_schema_version": "0.0.1", "authors": "Zoe, z@b.org"},
            "Couldn't find cookiecutter.json in {template}. Please give the "
            "path to the top folder of the template, where cookiecutter.json "
            "is.",
            id="template-without-settings",
        ),
    ],
)
def test_update_with_local_template_checks_saved_settings(
    template_settings, saved_settings, expected_error, tmp_path, mocker
):
    template = tmp_path / "template"
    template.mkdir()
    if template_settings is not None:
        (template / "cookiecutter.json").write_text(
            json.dumps(template_settings), encoding="utf-8"
        )
    saved_settings_file = tmp_path / "package" / "cookiecutter.json"
    saved_settings_file.parent.mkdir()
    saved_settings_file.write_text(
        json.dumps(saved_settings), encoding="utf-8"
    )
    mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    mocker.patch(
        "scikit_package.utils.cookie.io.proj_config_file", saved_settings_file
    )
    subprocess_run = mocker.patch("scikit_package.utils.cookie.subprocess.run")

    if expected_error is None:
        _run_cli(["update", "-e", str(template)])
        subprocess_run.assert_called_once()
    else:
        with pytest.raises(SystemExit) as excinfo:
            _run_cli(["update", "-e", str(template)])
        actual_error = str(excinfo.value)
        assert actual_error == expected_error.format(template=template)
        subprocess_run.assert_not_called()


@pytest.mark.parametrize(
    "saved_contributors, expected_contributors",
    [
        # Run `package update -e <path>` in the regolith package, which has
        # contributors saved in its cookiecutter.json. The contributors
        # that are passed to cookiecutter are shown as the default answer
        # at the contributors prompt.
        # C1: names without a credit, expect the standard credit to be
        #   added, with the project name left for cookiecutter to fill in.
        pytest.param(
            "Simon Billinge, Anthony Scopatz",
            "Simon Billinge, Anthony Scopatz, and contributors to the "
            "{{ cookiecutter.project_name }} project",
            id="names-only",
        ),
        # C2: names that end with the standard credit, expect the same
        #   text, with the project name left for cookiecutter to fill in.
        pytest.param(
            "Simon Billinge and contributors to the regolith project",
            "Simon Billinge and contributors to the "
            "{{ cookiecutter.project_name }} project",
            id="has-standard-credit",
        ),
        # C3: names that end with a credit in which the project name is
        #   written in another case, expect the saved text, without a
        #   second credit.
        pytest.param(
            "Simon Billinge, Anthony Scopatz and contributors to the "
            "Regolith project",
            "Simon Billinge, Anthony Scopatz and contributors to the "
            "Regolith project",
            id="has-credit-in-other-case",
        ),
        # C4: names that end with a credit in other words, expect the
        #   saved text, without a second credit.
        pytest.param(
            "Simon Billinge and Contributors to Regolith CMS project",
            "Simon Billinge and Contributors to Regolith CMS project",
            id="has-credit-in-other-words",
        ),
        # C5: a credit without names, in the form of an old default,
        #   expect no contributors, so that the default of the template
        #   is shown.
        pytest.param(
            "Contributors to regolith project",
            None,
            id="old-default",
        ),
        # C6: a credit without names in which the project name is written
        #   in another case, expect no contributors.
        pytest.param(
            "contributors to the Regolith project",
            None,
            id="credit-without-names",
        ),
        # C7: empty contributors, expect no contributors.
        pytest.param("", None, id="empty"),
    ],
)
def test_update_with_local_template_saved_contributors(
    saved_contributors, expected_contributors, tmp_path, mocker
):
    template = tmp_path / "template"
    template.mkdir()
    template_settings = {
        "_skpkg_schema_version": "0.0.1",
        "project_name": "diffpy.my-project",
        "contributors": "contributors to the {{ cookiecutter.project_name }}"
        " project",
    }
    (template / "cookiecutter.json").write_text(
        json.dumps(template_settings), encoding="utf-8"
    )
    saved_settings = {
        "_skpkg_schema_version": "0.0.1",
        "project_name": "regolith",
        "contributors": saved_contributors,
    }
    saved_settings_file = tmp_path / "package" / "cookiecutter.json"
    saved_settings_file.parent.mkdir()
    saved_settings_file.write_text(
        json.dumps(saved_settings), encoding="utf-8"
    )
    get_config_cmd = mocker.patch(
        "scikit_package.utils.cookie.io.get_config_cmd", return_value=[]
    )
    mocker.patch(
        "scikit_package.utils.cookie.io.proj_config_file", saved_settings_file
    )
    mocker.patch("scikit_package.utils.cookie.subprocess.run")

    _run_cli(["update", "-e", str(template)])

    actual_settings = get_config_cmd.call_args.kwargs["extra_context"]
    actual_contributors = actual_settings.get("contributors")
    assert actual_contributors == expected_contributors
