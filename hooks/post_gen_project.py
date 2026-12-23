import re
import shutil
from pathlib import Path

from packaging.utils import canonicalize_name

from scikit_package.utils.io import copy_all_files

# All cookie-cutter hooks run on project root, but good to enforce
ROOT = Path.cwd()

# The release of scikit-package/release-scripts that the workflow files in
# the .github/workflows directory of the template were copied from, and that
# they call. Update the files and this version together.
RELEASE_SCRIPTS_VERSION = "0.2.1"
WORKFLOW_INPUT = {
    "PROJECT": "{{ cookiecutter.project_name }}",
    "MAINTAINER_GITHUB_USERNAME": "{{ cookiecutter.authorized_maintainer_github_username }}",
    "C_EXTENSION": str(
        "{{ cookiecutter.project_needs_c_code_compiled }}" == "Yes"
    ).lower(),
    "HEADLESS": str(
        "{{ cookiecutter.project_has_gui_tests }}" == "Yes"
    ).lower(),
    "VERSION": RELEASE_SCRIPTS_VERSION,
}

# The default supported Python versions. Keep them the same as the defaults
# in cookiecutter.json.
DEFAULT_MIN_PYTHON_VERSION = "3.13"
DEFAULT_MAX_PYTHON_VERSION = "3.15"


def resolve_namespace_package_name(
    package_name="{{ cookiecutter.package_dir_name }}",
):
    """Resolve namespace package from package_dir_name and return list
    of submodule names.

    E.g., "my_namespace.my_submodule" -> ["my_namespace",
    "my_submodule"]
    """
    submodule_names = package_name.split(".")
    submodule_names = [module.strip().lower() for module in submodule_names]
    return submodule_names


def _suggest_badges(original, template):
    """Show updated badge definitions for badges the project uses."""
    readme = original.read_text(encoding="utf-8")
    blocks = readme.strip().split("\n\n")
    for block in template.read_text(encoding="utf-8").strip().split("\n\n"):
        if not block.startswith(".. |") or "| image:: " not in block:
            continue
        if block.partition(" image::")[0] in readme and block not in blocks:
            print(f"> Suggested README.rst badge update:\n{block}")


def _requirement_names(path):
    """Read package names without version constraints or comments."""
    text = path.read_text(encoding="utf-8")
    names = re.findall(r"^[ \t]*([A-Za-z0-9][\w.-]*)", text, re.MULTILINE)
    return {canonicalize_name(name) for name in names}


def _migrate_codespell(project_dir):
    """Append missing legacy entries to the dashed ignore lists."""
    for name in ("ignore_words.txt", "ignore_lines.txt"):
        legacy = project_dir / ".codespell" / name
        if not legacy.is_file():
            continue
        target = legacy.with_name(name.replace("_", "-"))
        with target.open("a+b") as stream:
            stream.seek(0)
            current = stream.read()
            source = legacy.read_bytes()
            if current.endswith(b"\n"):
                source = source.removeprefix(current)
            existing = set(current.splitlines())
            data = b"".join(
                line
                for line in source.splitlines(keepends=True)
                if not line.strip()
                or line.startswith(b";;")
                or line.rstrip(b"\r\n") not in existing
            )
            if data and current and not current.endswith(b"\n"):
                stream.write(b"\n")
            stream.write(data)
        legacy.unlink()


def update_package(
    github_repo_name="{{ cookiecutter.github_repo_name }}",
    package_dir_name="{{ cookiecutter.package_dir_name }}",
):
    """Copy all files from the old project directory to the new project
    directory, then remove example files."""
    # copy files from old project dir
    old_project_dir = Path().cwd().parents[0]
    current_project_dir = old_project_dir / github_repo_name
    for path in (
        current_project_dir / "README.rst",
        current_project_dir / "LICENSE.rst",
        current_project_dir / "CHANGELOG.rst",
        *current_project_dir.glob(".codespell/*.txt"),
        current_project_dir / "tests/conftest.py",
    ):
        name = path.relative_to(current_project_dir)
        original = old_project_dir / name
        if not original.is_file():
            continue
        if path.name == "README.rst":
            _suggest_badges(original, path)
        path.unlink()

    submodule_names = resolve_namespace_package_name(package_dir_name)
    app_name = f"{submodule_names[-1]}_app.py"
    app = old_project_dir.joinpath("src", *submodule_names, app_name)
    pyproject = current_project_dir / "pyproject.toml"
    if not app.is_file() and pyproject.is_file():
        # The template registers only its example app in this section.
        text = pyproject.read_text(encoding="utf-8")
        text, removed = re.subn(
            r"(?ms)^[ \t]*\[project\.scripts\].*?(?=^[ \t]*\[|\Z)", "", text
        )
        if removed:
            pyproject.write_text(text, encoding="utf-8")

    # FIXME (#783): Remove both template overrides in the next release.
    docs = current_project_dir / "docs"
    conf = docs / "source/conf.py"
    docs_txt = current_project_dir / "requirements/docs.txt"
    config = conf.read_bytes() if (old_project_dir / "docs").is_dir() else None
    shutil.rmtree(docs)
    if config is not None:
        conf.parent.mkdir(parents=True)
        conf.write_bytes(config)

    for path in (conf, *current_project_dir.glob("requirements/*.txt")):
        name = path.relative_to(current_project_dir).as_posix()
        original = old_project_dir / name
        if not original.is_file():
            continue
        if path in (conf, docs_txt):
            saved = original.read_text(encoding="utf-8")
            if path.read_text(encoding="utf-8") != saved:
                print(
                    f"> {name} was replaced with the template version. "
                    f"Run 'git diff --no-index {name} "
                    f"{github_repo_name}/{name}' from the original "
                    "project and restore any settings you need."
                )
            continue
        if path.name in ("tests.txt", "build.txt"):
            missing = sorted(
                _requirement_names(path) - _requirement_names(original)
            )
            if missing:
                entries = ", ".join(missing)
                print(
                    f"> The template lists {entries} in {name}, "
                    "which your file does not have. "
                    "Please add any packages you need."
                )
        path.unlink()

    copy_all_files(old_project_dir, current_project_dir, exists_ok=True)
    _migrate_codespell(current_project_dir)
    keep_project_claude_md(old_project_dir, current_project_dir)
    # remove example files
    example_files_not_in_src = [
        f"docs/source/api/{package_dir_name}.example_package.rst",
        "docs/source/getting-started.rst",
        "tests/test_functions.py",
        "docs/source/img/scikit-package-logo-text.png",
        "docs/source/snippets/example-table.rst",
        ".readthedocs.yaml",
    ]
    example_files_in_src = [
        "functions.py",
        app_name,
    ]
    example_files_in_src = [
        f"src/{'/'.join(submodule_names)}/{f}" for f in example_files_in_src
    ]
    example_files = [*example_files_not_in_src, *example_files_in_src]
    for file in example_files:
        example_file = current_project_dir / file
        original = old_project_dir / file
        if original.is_file():
            shutil.copy2(original, example_file)
        else:
            example_file.unlink(missing_ok=True)


def keep_project_claude_md(old_project_dir, current_project_dir):
    """Keep the project's own CLAUDE.md and make it import AGENTS.md.

    AGENTS.md holds the group standards and always comes from the
    template. CLAUDE.md holds the project's own instructions, so the old
    one replaces the template's. Claude Code does not read AGENTS.md
    when a CLAUDE.md exists unless the CLAUDE.md imports it, so the
    import is added if it is missing.

    Parameters
    ----------
    old_project_dir : Path
        The path to the project before the update.
    current_project_dir : Path
        The path to the updated project.
    """
    agents_import = "@AGENTS.md"
    old_claude_md = old_project_dir / "CLAUDE.md"
    # A CLAUDE.md that links to AGENTS.md has no content of its own.
    if not old_claude_md.is_file() or old_claude_md.is_symlink():
        return
    instructions = old_claude_md.read_text(encoding="utf-8")
    if agents_import not in instructions:
        instructions = f"{agents_import}\n\n{instructions}"
    current_claude_md = current_project_dir / "CLAUDE.md"
    current_claude_md.write_text(instructions, encoding="utf-8")


def __gen_init__(module_name):
    """Generate __init__.py file for namespace module."""
    __init__ = r"""#!/usr/bin/env python
##############################################################################
# {%- set copyright %}(c) {% now 'utc', '%Y' %}{% endset %}
# {{ cookiecutter.license_holders | wrap_credits(copyright) }}
# All rights reserved.
#
# File coded by: Billinge Group members and community contributors.
#
# See GitHub contributions for a more detailed list of contributors.
# https://github.com/{{ cookiecutter.github_username_or_orgname }}/{{ cookiecutter.github_repo_name }}/graphs/contributors
#
# See LICENSE.rst for license information.
#
##############################################################################
"""  # noqa: E999
    return __init__


def __gen_setuppy__():
    base_module_name = "{{ cookiecutter.project_name }}".split(".")[-1].strip()
    setuppy = (
        """#!/usr/bin/env python

# Extensions script for {{ cookiecutter.project_name }}

import os
import re
import sys
import glob
from setuptools import setup
from setuptools import Extension

# Define extension arguments here
ext_kws = {
        'libraries' : [],
        'extra_compile_args' : [],
        'extra_link_args' : [],
        'include_dirs' : [],
}

"""
        + f"""def create_extensions():
    \"Initialize Extension objects for the setup function.\"
    ext = Extension('{{ cookiecutter.package_dir_name }}.{base_module_name}',
                    glob.glob('src/extensions/*.cpp'),
                    **ext_kws)
    return [ext]


# Extensions not included in pyproject.toml
setup_args = dict(
    ext_modules = [],
)


if __name__ == '__main__':
    setup_args['ext_modules'] = create_extensions()
    setup(**setup_args)

"""
    )
    return setuppy


def add_supermodules(ROOT, name):
    """Add module packages for each leading period."""
    src_dir = ROOT / "src"
    c_dir = src_dir  # Current directory

    package_dir_name = "{{ cookiecutter.package_dir_name }}"
    cp_dir = c_dir / package_dir_name  # Current package directory

    # Get the necessary modules given the period spacings
    module_names = name.split(".")
    for i, module in enumerate(module_names):
        module_names[i] = module.strip().lower()

    # The last module is not a namespace module
    ns_module_names = module_names[:-1]

    # Create a subdirectory for each parsed module
    for ns_module_name in ns_module_names:
        # Create module directory and move files
        d_dir = c_dir / ns_module_name  # Destination directory
        try:
            d_dir.mkdir(parents=False, exist_ok=False)
        # Should never occur as the parent directory is tracked by c_dir
        except FileNotFoundError:
            print(
                f"Parent directory {c_dir} not found. This is likely an issue with cookiecutter."
            )
        # Should never occur from how we do our naming
        except FileExistsError:
            print(
                f"Duplicate directory names {d_dir} found. This is likely an issue with cookiecutter."
            )
        shutil.move(cp_dir, d_dir)

        # Make __init__.py file
        init_file = d_dir / "__init__.py"
        with open(init_file, "w", encoding="utf-8") as ifile:
            ifile.write(__gen_init__(ns_module_name))
        c_dir = c_dir / ns_module_name
        cp_dir = c_dir / package_dir_name

    # Rename the final destination module
    cp_dir.rename(c_dir / module_names[-1])


def wrapper_setup():
    """Generate setup.py file for C extensions."""
    src_dir = ROOT / "src"
    ext_dir = src_dir / "extensions"
    try:
        ext_dir.mkdir(parents=False, exist_ok=False)
    # Should never occur as the parent directory is src
    except FileNotFoundError:
        print(
            f"Parent directory {src_dir} not found. This is likely an issue with cookiecutter."
        )
    # Can occur if user names the package extensions
    except FileExistsError:
        print(
            f"Duplicate directory names {src_dir} found. You cannot name your project 'extensions*'."
        )

    # Make __init__.py file
    setuppy_file = ROOT / "setup.py"
    with open(setuppy_file, "w", encoding="utf-8") as spfile:
        spfile.write(__gen_setuppy__())


def fill_workflow_placeholders(content, workflow_input):
    """Replace the placeholders in the content of a workflow file.

    A placeholder is a key and a default value, separated by a slash and
    enclosed in double curly braces, such as ``PROJECT/PROJECT_NAME``.
    GitHub expressions, such as ``secrets.PYPI_TOKEN`` in double curly
    braces, have no slash and are left as they are.

    Parameters
    ----------
    content : str
        The content of the workflow file.
    workflow_input : dict
        The values to write, keyed by placeholder key. A placeholder
        whose key is not in the dict is replaced by its default.

    Returns
    -------
    str
        The content with every placeholder replaced.
    """

    def replace_match(match):
        key = match.group(1)
        default = match.group(2)
        return str(workflow_input.get(key, default))

    pattern = re.compile(r"\{\{\s*(\w+)\s*/\s*([^\s\}]+)\s*\}\}")
    return pattern.sub(replace_match, content)


def update_workflow(workflow_dir=None, workflow_input=None):
    """Fill in the GitHub workflow .yml files with user input.

    The workflow files come with the template, so no network is needed.

    Parameters
    ----------
    workflow_dir : Path, optional
        The directory that holds the workflow files. The default is
        ``.github/workflows`` in the generated project.
    workflow_input : dict, optional
        The values to write, keyed by placeholder key. The default is
        the user input given to cookiecutter.
    """
    if workflow_dir is None:
        workflow_dir = ROOT / ".github" / "workflows"
    if workflow_input is None:
        workflow_input = WORKFLOW_INPUT
    for workflow_file in sorted(workflow_dir.glob("*.yml")):
        content = workflow_file.read_text(encoding="utf-8")
        content = fill_workflow_placeholders(content, workflow_input)
        workflow_file.write_text(content, encoding="utf-8", newline="\n")


def main():
    """Execute when user runs cookiecutter."""
    if "." in "{{ cookiecutter.project_name }}":
        add_supermodules(ROOT, "{{ cookiecutter.package_dir_name }}")
    if "{{ cookiecutter.project_needs_c_code_compiled }}" == "Yes":
        wrapper_setup()
    update_workflow()
    print(
        f"""
    Congratulations! A new Python project is created!
    Enter the directory with `cd {{cookiecutter.project_name}}`.

    Are you starting a new project or Are you migrating an existing project?
    Visit https://scikit-package.github.io/scikit-package/overview.html for more!

    If you have any additional questions, please read our FAQ section or leave issues below:

    FAQ: https://scikit-package.github.io/scikit-package/frequently-asked-questions
    GitHub issues: https://github.com/scikit-package/scikit-package/issues
    """
    )

    # Dynamically check if the user has selected a non-default Python version
    if (
        "{{ cookiecutter.minimum_supported_python_version }}"
        != DEFAULT_MIN_PYTHON_VERSION
        or "{{ cookiecutter.maximum_supported_python_version }}"
        != DEFAULT_MAX_PYTHON_VERSION
    ):
        print(
            "ACTION REQUIRED (non-default Python versions): You've entered Python versions outside of the default according to "
            "https://scientific-python.org/specs/spec-0000/. Please consider specifying Python versions following the instructions in the link below:\n"
            "\nFAQ: https://scikit-package.github.io/cookiecutter/frequently-asked-questions.html#github-actions\n"
        )


if __name__ == "__main__":
    main()
    if "{{ cookiecutter._is_skpkg_update }}" == "Yes":
        update_package()
