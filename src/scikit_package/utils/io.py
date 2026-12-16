import json
import os
import shutil
from pathlib import Path

import requests

from scikit_package.utils import io

SKPKG_USER_CONFIG_FILE = "~/.skpkgrc"
try:
    config_file = os.environ["SKPKG_CONFIG_FILE"]
except KeyError:
    config_file = SKPKG_USER_CONFIG_FILE
config_file = os.path.expandvars(config_file)
config_file = Path(config_file).expanduser()

SKPKG_PROJ_CONFIG_FILE = "cookiecutter.json"
proj_config_file = Path(SKPKG_PROJ_CONFIG_FILE).expanduser()

# The supported Python versions move with time, so they come from the
# template and not from the settings saved in the project.
PYTHON_VERSION_SETTINGS = (
    "minimum_supported_python_version",
    "maximum_supported_python_version",
)


def read_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.readlines()


def write_file(path, lines):
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)


def create_example_files(target_dir, example_files):
    """Generate example files in the created package.

    Create example files in the created package according to the passed file
    names and contents.

    Parameters
    ----------
    target_dir : Path
        Path to the target dir where the example files are created.
    example_files : dict
        A dict where the keys are example file names and the values are
        their contents.

    Returns
    -------
    None
    """
    if not target_dir.exits():
        raise FileNotFoundError(
            f"Unable to find the target dir: {str(target_dir)}. "
            "Please leave an issue on GitHub."
        )
    for name, content in example_files.items():
        file_path = target_dir / name
        file_path.write_text(content, encoding="utf-8")


def copy_all_files(source_dir, target_dir, exists_ok=False):
    """Copies files from a source directory to a target directory.

    Copy all files from source_dir to target_dir. If target_dir is inside
    source_dir, only copy files that are not in target_dir.

    Parameters
    ----------
    source_dir : Path
        The source dir from which all the files will be copied recursively.
    project_dir : Path
        The path to the output directory where the files will be copied to.
    exists_ok : bool
        If False (default), raises FileExistsError if the file exists in both
        source_dir and target_dir.
        If True, files with duplicated names will be skipped and won't be
        copied into target_dir.

    Return
    ------
    None
    """
    if not source_dir.exists():
        raise FileNotFoundError(
            f"Unable to find the source directory: {str(source_dir)}."
        )

    if not any(source_dir.iterdir()):
        raise FileNotFoundError(
            f"Source directory {str(source_dir)} found "
            "but it contains no files."
        )
    files_in_source_dir = []
    for item in source_dir.glob("**/*"):
        if item.is_file() and not item.is_relative_to(target_dir):
            files_in_source_dir.append(item)
    duplicate_files = []
    for item in files_in_source_dir:
        relative_path = item.relative_to(source_dir)
        dest = target_dir / relative_path
        if dest.exists():
            duplicate_files.append(item)
    if not exists_ok and len(duplicate_files) != 0:
        duplicate_names = [file.name for file in duplicate_files]
        raise FileExistsError(
            f"{duplicate_names} already exists in target dir "
            f"{str(target_dir)}."
        )
    for item in files_in_source_dir:
        if item not in duplicate_files:
            relative_path = item.relative_to(source_dir)
            dest = target_dir / relative_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(item, dest)
    return


def read_skpkg_config(config_path=config_file):
    """Read the ~/.skpkgrc configuration file."""
    if not config_path.exists():
        raise FileNotFoundError(
            f"scikit-packag configuration file {str(config_file)} is "
            "not found. Please try again after  running "
            f"'touch {str(config_file)}'."
        )
    with config_path.open(encoding="utf-8") as f:
        return json.load(f)


def get_config_value(key, config_path=config_file):
    """Given the key, get the value from ~/.skpkgrc."""
    value = io.read_skpkg_config(config_path).get(key, None)
    if not value:
        raise KeyError(
            f"No '{key}' is found in your ~/.skpkgrc file. "
            f"Please set '{key}' as instructed in the documentation."
        )
    return value


def get_config_path_value(key, config_path=config_file):
    """Given the key, get the value from ~/.skpkgrc as an absolute path.

    Environment variables and a leading ``~`` are expanded, so that a
    value such as ``~/dev/feedstocks`` resolves on every platform.
    """
    value = get_config_value(key, config_path)
    return Path(os.path.expandvars(value)).expanduser()


def get_latest_release_tag(owner, repo):
    """Get the latest release tag from a GitHub repository."""
    url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()["tag_name"]


def get_config_cmd(
    config_file=config_file,
    proj_config_file=proj_config_file,
    *,
    extra_context=None,
):
    """Return the cookiecutter arguments for the saved settings.

    The settings saved in the project become the default answers to the
    prompts. The supported Python versions are left out, so that the
    prompts show the versions of the current template and a package
    moves to them when it is updated.

    Parameters
    ----------
    config_file : Path
        The path to the user configuration file, ``~/.skpkgrc`` by
        default.
    proj_config_file : Path
        The path to the settings saved in the project,
        ``cookiecutter.json`` by default.
    extra_context : dict, optional
        The checked settings to use instead of rereading the project file.

    Returns
    -------
    list of str
        The arguments to add to the cookiecutter command.
    """
    config_cmd = []
    if config_file.exists():
        config_cmd.extend(["--config-file", str(config_file)])
    if extra_context is None and proj_config_file.exists():
        extra_context = read_skpkg_config(proj_config_file)
    if extra_context:
        extra_context_cmd = []
        for key, value in extra_context.items():
            if isinstance(value, list) or key in PYTHON_VERSION_SETTINGS:
                continue
            cmd = key + "=" + value
            extra_context_cmd.append(cmd)
        config_cmd.extend(extra_context_cmd)
        if any(key in extra_context for key in PYTHON_VERSION_SETTINGS):
            print(
                "> The supported Python versions saved in "
                f"{proj_config_file.name} are not used. The prompts show "
                "the current default versions. Please press Enter to "
                "accept them, or type the versions that your package needs."
            )
    return config_cmd
