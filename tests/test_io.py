import json
import re
from pathlib import Path

import pytest

from scikit_package.utils.io import (
    copy_all_files,
    get_config_cmd,
    get_config_path_value,
)


@pytest.mark.parametrize(
    "configured_value, expected_path",
    [
        # Test that a configured path is expanded to an absolute path
        # C1: Leading ~, expect the home directory substituted
        ("~/dev/feedstocks", Path.home() / "dev" / "feedstocks"),
        # C2: Trailing separator, expect it dropped
        ("~/dev/feedstocks/", Path.home() / "dev" / "feedstocks"),
        # C3: Environment variable, expect its value substituted
        ("$SKPKG_TEST_ROOT/feedstocks", Path("/tmp/skpkg") / "feedstocks"),
        # C4: Already absolute, expect it unchanged
        (str(Path.home() / "feedstocks"), Path.home() / "feedstocks"),
    ],
)
def test_get_config_path_value(
    configured_value, expected_path, tmp_path, monkeypatch
):
    monkeypatch.setenv("SKPKG_TEST_ROOT", "/tmp/skpkg")
    config_path = tmp_path / ".skpkgrc"
    config_path.write_text(json.dumps({"feedstock_path": configured_value}))
    assert (
        get_config_path_value("feedstock_path", config_path) == expected_path
    )


@pytest.mark.parametrize(
    "saved_settings, expected_config_cmd",
    [
        # Build the cookiecutter arguments from the settings saved in the
        # cookiecutter.json of a project.
        # C1: text settings, expect one key=value argument for each.
        pytest.param(
            {"project_name": "my-package", "authors": "Zoë <z@example.org>"},
            ["project_name=my-package", "authors=Zoë <z@example.org>"],
            id="text-settings",
        ),
        # C2: saved supported Python versions, expect them to be left out,
        #   so that the prompts show the versions of the current template.
        pytest.param(
            {
                "project_name": "my-package",
                "minimum_supported_python_version": "3.12",
                "maximum_supported_python_version": "3.14",
            },
            ["project_name=my-package"],
            id="python-versions-left-out",
        ),
        # C3: a setting saved as a list of choices, expect it to be left
        #   out.
        pytest.param(
            {"project_name": "my-package", "choices": ["No", "Yes"]},
            ["project_name=my-package"],
            id="list-left-out",
        ),
    ],
)
def test_get_config_cmd(saved_settings, expected_config_cmd, tmp_path):
    proj_config_file = tmp_path / "cookiecutter.json"
    proj_config_file.write_text(json.dumps(saved_settings), encoding="utf-8")
    missing_config_file = tmp_path / ".skpkgrc"

    actual_config_cmd = get_config_cmd(missing_config_file, proj_config_file)

    assert actual_config_cmd == expected_config_cmd


def test_get_config_cmd_says_python_versions_are_not_used(tmp_path, capsys):
    # C1: saved settings that hold a supported Python version, expect a
    #   message that it is not used and what the user can do.
    proj_config_file = tmp_path / "cookiecutter.json"
    proj_config_file.write_text(
        json.dumps({"minimum_supported_python_version": "3.12"}),
        encoding="utf-8",
    )

    get_config_cmd(tmp_path / ".skpkgrc", proj_config_file)

    actual_message = capsys.readouterr().out
    expected_message = (
        "> The supported Python versions saved in cookiecutter.json are not "
        "used. The prompts show the current default versions. Please press "
        "Enter to accept them, or type the versions that your package "
        "needs.\n"
    )
    assert actual_message == expected_message


# C1: Source dir and target dir exist. Some files exist in target have the
#  the same name as the files in source dir and exists_ok is set to be
#  True. Expect files exist in target are not overwritten and all other files
#  from the source dir are copied over.
# C2: Source dir and target dir exist. Target dir is inside source
#  dir and exists_ok is set to be True. Expect all other files in source
#  dir are copied to target dir and the files already exist inside target
#  dir before the copying are not changed.
def test_copy_all_files(user_filesystem):
    source_dir = user_filesystem / "package-dir"
    expected_files = {
        # files already exists in target dir
        ".git/COMMIT_EDITMSG": (
            "The file already exists in the new project\n"
            "skpkg: last commit message in skpkg-package\n"
        ),
        "docs/source/tutorial.rst": (
            "The file already exists in the new project\n"
            "The tutorial for skpkg-package.\n"
        ),
        # files only in source dir
        "README.rst": (
            "|Icon| |title|_\n"
            "===============\n"
            "\n"
            ".. |title| replace:: title of README.rst in skpkg-package\n"
        ),
        "docs/source/index.rst": (
            "#######\n"
            "|title|\n"
            "#######\n"
            "\n"
            ".. |title| replace:: title of skpkg-package documentation\n"
        ),
    }
    # files with duplicated name exist in target_dir
    target_dir = user_filesystem / "target-dir"
    copy_all_files(source_dir, target_dir, exists_ok=True)
    for file_name, file_content in expected_files.items():
        file_path = target_dir / file_name
        actual_content = file_path.read_text()
        expected_content = file_content
        assert actual_content == expected_content
    # target_dir is inside source_dir
    target_dir = source_dir / "target-dir-inside-package-dir"
    copy_all_files(source_dir, target_dir, exists_ok=True)
    for file_name, file_content in expected_files.items():
        file_path = target_dir / file_name
        actual_content = file_path.read_text()
        expected_content = file_content
        assert actual_content == expected_content


# C1: An non-existing source dir and an existing target dir.
#  Expect FileNotFoundError.
# C2: An empty source dir and an existing target dir.
#  Expect FlileNotFoundError.
# C3: Existing source dir and target dir, but there is a file with the same
#  name found in both dirs and exists_ok is set to be False.
#  Expect FileExistsError.
def test_copy_all_files_bad(user_filesystem):
    # non-existing source directory
    non_existing_source_dir = user_filesystem / "other-dir"
    assert not non_existing_source_dir.exists()
    package_dir = user_filesystem / "package-dir"
    with pytest.raises(
        FileNotFoundError,
        match=re.escape(
            "Unable to find the source directory: "
            f"{str(non_existing_source_dir)}."
        ),
    ):
        copy_all_files(non_existing_source_dir, package_dir)

    # empty source directory
    empty_source_dir = user_filesystem / "empty-source-dir"
    assert empty_source_dir.exists() and (not any(empty_source_dir.iterdir()))
    with pytest.raises(
        FileNotFoundError,
        match=re.escape(
            f"Source directory {str(empty_source_dir)} found "
            "but it contains no files."
        ),
    ):
        copy_all_files(empty_source_dir, package_dir)

    # a file with the same name found in both dirs and exists_ok=False.
    source_dir = user_filesystem / "package-dir"
    target_dir = source_dir / "target-dir-inside-package-dir"
    duplicate_names = ["COMMIT_EDITMSG", "tutorial.rst"]
    with pytest.raises(
        FileExistsError,
    ) as error:
        copy_all_files(source_dir, target_dir, exists_ok=False)
        actual_error_message = str(error.value)
        assert str(target_dir) in actual_error_message
        for name in duplicate_names:
            assert name in actual_error_message
