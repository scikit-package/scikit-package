import importlib
import re
import tomllib
from pathlib import Path

import pytest
from cookiecutter.main import cookiecutter

from scikit_package.cli.update.conda_forge import (
    _get_repo_slug,
    _list_feedstock,
    _run_commands,
    _update_meta_yaml,
)


def test_update_meta_yaml_realistic(tmpdir):
    original_meta = """{%- set version = "1.0.5" -%}
package:
  name: {{ name|lower }}
  version: {{ version }}

source:
  url: https://pypi.org/packages/source/{{ name[0] }}/{{ name }}/{{ name }}-{{ version }}.tar.gz  # noqa: E501
  sha256: 1b71d398d73800db32b09785af0e7
"""
    new_version = "1.0.6"
    new_sha256 = "123456789abcdef0123456789"
    expected_updated_meta = """{%- set version = "1.0.6" -%}
package:
  name: {{ name|lower }}
  version: {{ version }}

source:
  url: https://pypi.org/packages/source/{{ name[0] }}/{{ name }}/{{ name }}-{{ version }}.tar.gz  # noqa: E501
  sha256: 123456789abcdef0123456789
"""
    meta_file = Path(tmpdir) / "meta.yaml"
    meta_file.write_text(original_meta)
    _update_meta_yaml(str(meta_file), new_version, new_sha256)
    updated_meta = meta_file.read_text()
    assert updated_meta == expected_updated_meta


@pytest.mark.parametrize(
    "original_meta, expected_updated_meta",
    [
        # Test that only the source sha256 and the version are rewritten
        (  # C1: Jinja version with no dashes, expect version and sha256 set
            '{% set version = "1.0.5" %}\n'
            "source:\n"
            "  sha256: 1b71d398d73800db32b09785af0e7\n",
            '{% set version = "1.0.6" %}\n'
            "source:\n"
            "  sha256: 123456789abcdef0123456789\n",
        ),
        (  # C2: sha256 held in a Jinja variable, expect the variable set
            '{% set version = "1.0.5" %}\n'
            '{% set sha256 = "1b71d398d73800db32b09785af0e7" %}\n'
            "source:\n"
            "  sha256: {{ sha256 }}\n",
            '{% set version = "1.0.6" %}\n'
            '{% set sha256 = "123456789abcdef0123456789" %}\n'
            "source:\n"
            "  sha256: {{ sha256 }}\n",
        ),
        (  # C3: sha256 outside source, expect only the source one rewritten
            '{% set version = "1.0.5" %}\n'
            "source:\n"
            "  sha256: 1b71d398d73800db32b09785af0e7\n"
            "test:\n"
            "  sha256: 0000000000000000000000000\n",
            '{% set version = "1.0.6" %}\n'
            "source:\n"
            "  sha256: 123456789abcdef0123456789\n"
            "test:\n"
            "  sha256: 0000000000000000000000000\n",
        ),
    ],
)
def test_update_meta_yaml(original_meta, expected_updated_meta, tmp_path):
    meta_file = tmp_path / "meta.yaml"
    meta_file.write_text(original_meta)
    _update_meta_yaml(str(meta_file), "1.0.6", "123456789abcdef0123456789")
    assert meta_file.read_text() == expected_updated_meta


@pytest.mark.parametrize(
    "original_meta, expected_error_msg",
    [
        # Test that an ambiguous recipe is refused instead of corrupted
        (  # C1: No version line, expect the recipe reported as unsupported
            "source:\n  sha256: 1b71d398d73800db32b09785af0e7\n",
            "No '{% set version = ... %}' line was found",
        ),
        (  # C2: Two sources, expect the count reported so nothing is guessed
            '{% set version = "1.0.5" %}\n'
            "source:\n"
            "  - url: https://example.com/a.tar.gz\n"
            "    sha256: 1b71d398d73800db32b09785af0e7\n"
            "  - url: https://example.com/b.tar.gz\n"
            "    sha256: 0000000000000000000000000\n",
            "found 2",
        ),
        (  # C3: No sha256 at all, expect the count reported as zero
            '{% set version = "1.0.5" %}\npackage:\n  name: example\n',
            "found 0",
        ),
    ],
)
def test_update_meta_yaml_bad_recipe(
    original_meta, expected_error_msg, tmp_path
):
    meta_file = tmp_path / "meta.yaml"
    meta_file.write_text(original_meta)
    with pytest.raises(ValueError, match=re.escape(expected_error_msg)):
        _update_meta_yaml(str(meta_file), "1.0.6", "123456789abcdef0123456789")
    # The recipe is left untouched when it cannot be updated safely
    assert meta_file.read_text() == original_meta


@pytest.mark.parametrize(
    "url, expected_slug",
    [
        # Test that equivalent GitHub remote URLs compare equal
        # C1: HTTPS URL with the .git suffix
        (
            "https://github.com/conda-forge/my-package-feedstock.git",
            "conda-forge/my-package-feedstock",
        ),
        # C2: HTTPS URL without the .git suffix
        (
            "https://github.com/conda-forge/my-package-feedstock",
            "conda-forge/my-package-feedstock",
        ),
        # C3: SSH URL, expect the same slug as the HTTPS forms
        (
            "git@github.com:conda-forge/my-package-feedstock.git",
            "conda-forge/my-package-feedstock",
        ),
        # C4: Mixed case and a trailing slash, expect lowercase and no slash
        (
            "https://github.com/Conda-Forge/My-Package-Feedstock/",
            "conda-forge/my-package-feedstock",
        ),
    ],
)
def test_get_repo_slug(url, expected_slug):
    assert _get_repo_slug(url) == expected_slug


def test_run_commands_quotes_pull_request_title(tmp_path, mocker):
    # C1: release version 1.2.3 of a feedstock, expect the pull request
    #   title to be in double quotes. The Windows shell does not treat
    #   single quotes as quotes, so it would split a single-quoted title
    #   into two arguments.
    module = "scikit_package.cli.update.conda_forge"
    for check in [
        "_check_working_tree_clean",
        "_check_remote_exists",
        "_check_branch_exists",
        "_update_meta_yaml",
    ]:
        mocker.patch(f"{module}.{check}")
    mocker.patch(f"{module}._get_upstream_default_branch", return_value="main")
    mocker.patch(f"{module}.auth.get_current_branch", return_value="main")
    run = mocker.patch(f"{module}.run")

    _run_commands(
        tmp_path, tmp_path / "meta.yaml", "1.2.3", "sha", "user", "my-package"
    )

    actual_commands = [call.args[0] for call in run.call_args_list]
    expected_pr_command = (
        'gh pr create --base main --head user:1.2.3 --title "Release 1.2.3" '
    )
    assert actual_commands[-1] == expected_pr_command
    assert not any("'" in command for command in actual_commands)


def test_list_feedstock(tmp_path):
    # Test that only feedstock directories are listed, sorted by name
    for dir_name in ("b-feedstock", "a-feedstock", "not-a-package"):
        (tmp_path / dir_name).mkdir()
    (tmp_path / "c-feedstock").write_text("a file, not a directory")
    assert _list_feedstock(tmp_path) == ["a-feedstock", "b-feedstock"]


@pytest.mark.parametrize(
    "is_dir_created, expected_error_msg",
    [
        # Test that an unusable feedstock directory is reported clearly
        # C1: Directory holds no feedstocks, expect the user told to clone
        (True, "No feedstocks found in"),
        # C2: Directory is missing, expect the user pointed at ~/.skpkgrc
        (False, "was not found"),
    ],
)
def test_list_feedstock_bad_directory(
    is_dir_created, expected_error_msg, tmp_path
):
    feedstock_path = tmp_path / "feedstocks"
    if is_dir_created:
        feedstock_path.mkdir()
    with pytest.raises(ValueError, match=expected_error_msg):
        _list_feedstock(feedstock_path)


@pytest.mark.parametrize(
    "package_name, expected_submodules",
    [
        ("my_project", ["my_project"]),
        ("my_project.submodule", ["my_project", "submodule"]),
        ("diffpy.my_project.submodule", ["diffpy", "my_project", "submodule"]),
    ],
)
def test_resolve_namespace_package_name(package_name, expected_submodules):
    spec = importlib.util.spec_from_file_location(
        "post_gen_project",
        Path(__file__).parents[1] / "hooks" / "post_gen_project.py",
    )
    post_gen_project = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(post_gen_project)

    actual_submodules = post_gen_project.resolve_namespace_package_name(
        package_name
    )
    assert actual_submodules == expected_submodules


def test_update_package(user_filesystem, mocker):
    # C1: Run update_package to copy files from old-package-dir to
    #    new-package-dir and remove example files.
    #    Expect files in the old-package-dir to be copied to the
    #    new-package-dir, and example files are removed.
    spec = importlib.util.spec_from_file_location(
        "post_gen_project",
        Path(__file__).parents[1] / "hooks" / "post_gen_project.py",
    )
    post_gen_project = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(post_gen_project)
    # set up directory structure
    old_package_dir = user_filesystem / "my_package"
    new_package_dir = old_package_dir / "my_package"
    package_dir_name = "my_package"
    github_repo_name = "my_package"
    example_files = [
        f"docs/source/api/{package_dir_name}.example_package.rst",
        "docs/source/getting-started.rst",
        "tests/test_functions.py",
        "docs/source/img/scikit-package-logo-text.png",
        "docs/source/snippets/example-table.rst",
        f"src/{package_dir_name}/functions.py",
    ]
    example_file_paths = []
    for f in example_files:
        file_path = new_package_dir / f
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("example content")
        example_file_paths.append(file_path)
    old_package_file = old_package_dir / "README.md"
    old_package_file.write_text("# Old Package")
    # run update_package
    mocker.patch("pathlib.Path.cwd", return_value=new_package_dir)
    post_gen_project.update_package(
        github_repo_name=github_repo_name, package_dir_name=package_dir_name
    )
    # check that old package file is copied
    new_package_file = new_package_dir / "README.md"
    expected_content = "# Old Package"
    actual_content = new_package_file.read_text()
    assert actual_content == expected_content
    # check that example files are removed
    for file_path in example_file_paths:
        assert not file_path.exists()


@pytest.mark.parametrize(
    "requirements, expected_pip_txt",
    [
        # Test which project files survive an update and which are replaced.
        pytest.param(  # C1: Custom dependencies, expect both files unchanged
            {"requirements/pip.txt": b"scipy\n"},
            b"scipy\n",
            id="custom-requirements",
        ),
        pytest.param(  # C2: numpy>=2 with CRLF, expect both preserved
            {"requirements/pip.txt": b"numpy>=2\r\n"},
            b"numpy>=2\r\n",
            id="windows-newlines",
        ),
        pytest.param(  # C3: Missing pip.txt, expect the template file
            {},
            b"numpy\n",
            id="missing-requirements-file",
        ),
    ],
)
def test_update_keeps_project_files(
    requirements, expected_pip_txt, post_gen_project, tmp_path, mocker, capsys
):
    project = tmp_path / "demo"
    keep = {
        "README.rst": b".. |CI| image:: old-badge\n\nProject description",
        "LICENSE.rst": b"My license",
        "CHANGELOG.rst": b"Release history",
        "tests/conftest.py": b"# Project fixtures",
        "src/demo/demo_app.py": b"# Project app",
        "requirements/conda.txt": b"scipy\n",
    }
    update = {
        "docs/source/conf.py": b"extensions = ['new_extension']",
        "requirements/docs.txt": b"new_extension\n",
    }
    original = {**keep, **dict.fromkeys(update, b"old"), **requirements}
    template = {
        **dict.fromkeys(keep, b"template"),
        **update,
        "README.rst": b".. |CI| image:: new-badge\n\nExample description",
        "requirements/pip.txt": b"numpy\n",
        "requirements/conda.txt": b"numpy\n",
    }
    for root, files in ((tmp_path, original), (project, template)):
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    mocker.patch("pathlib.Path.cwd", return_value=project)

    post_gen_project.update_package("demo", "demo")

    for name, content in {**keep, **update}.items():
        assert (project / name).read_bytes() == content
    assert (project / "requirements/pip.txt").read_bytes() == expected_pip_txt
    output = capsys.readouterr().out
    assert "new-badge" in output
    assert "Example description" not in output
    assert "Review the template" not in output
    assert "pip.txt" not in output
    assert "conda.txt" not in output
    for name in update:
        assert f"{name} was replaced" in output
        assert f"git diff --no-index {name} demo/{name}" in output


@pytest.mark.parametrize(
    "filename, template, saved, expected_notices",
    [
        # Test that suggestions include only missing test or build packages.
        pytest.param(  # C1: Two missing test packages, expect both listed
            "tests.txt",
            "flake8>=7\npytest\nscikit-package  # tooling\n",
            "pytest\n",
            [
                "> The template lists flake8, scikit-package in "
                "requirements/tests.txt, which your file does not have. "
                "Please add any packages you need."
            ],
            id="missing-test-packages",
        ),
        pytest.param(  # C2: Same package names, expect no suggestion
            "tests.txt",
            "numpy\nflake8\nscikit-package\n",
            "numpy>=2\r\nflake8 \r\n  scikit_package  # CLI\r\n",
            [],
            id="versions-spaces-and-comments",
        ),
        pytest.param(  # C3: Missing build dependency, expect a suggestion
            "build.txt",
            "setuptools>=70\n",
            "",
            [
                "> The template lists setuptools in requirements/build.txt, "
                "which your file does not have. "
                "Please add any packages you need."
            ],
            id="missing-build-package",
        ),
        pytest.param(  # C4: Comment-only build.txt, expect no suggestion
            "build.txt",
            "# No build dependencies\n\n",
            "setuptools\n",
            [],
            id="empty-build-list",
        ),
    ],
)
def test_update_requirement_suggestions(
    filename,
    template,
    saved,
    expected_notices,
    post_gen_project,
    tmp_path,
    mocker,
    capsys,
):
    project = tmp_path / "demo"
    (project / "docs").mkdir(parents=True)
    for root, content in ((tmp_path, saved), (project, template)):
        (root / "requirements").mkdir()
        (root / "requirements" / filename).write_bytes(content.encode())
    mocker.patch("pathlib.Path.cwd", return_value=project)

    post_gen_project.update_package("demo", "demo")

    assert (project / "requirements" / filename).read_bytes() == saved.encode()
    assert capsys.readouterr().out.splitlines() == expected_notices


@pytest.mark.parametrize(
    "project_badge",
    [
        # Test that the update suggests changes only to outdated badges.
        pytest.param(  # C1: Matching README badge, expect no suggestion
            "CI",
            id="matching-badge",
        ),
        pytest.param(  # C2: Unused template badge, expect no suggestion
            "Coverage",
            id="unused-badge",
        ),
    ],
)
def test_unchanged_readme_badges(
    project_badge, post_gen_project, tmp_path, capsys
):
    original = tmp_path / "README.rst"
    template = tmp_path / "template.rst"
    badge = ".. |{}| image:: ci.svg\n   :target: ci.html\n\n"
    original.write_text(badge.format(project_badge) + "Project description")
    template.write_text(badge.format("CI") + "Example description")

    post_gen_project._suggest_badges(original, template)

    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "old_files, expected_ignore_words",
    [
        # Test migration of both codespell ignore lists to dashed names.
        pytest.param(  # C1: Dashed file only, expect no change
            {"ignore-words.txt": b"kept\r\n"},
            b"kept\r\n",
            id="dashed",
        ),
        pytest.param(  # C2: Legacy file only, expect both lists merged
            {"ignore_words.txt": b"old\n"},
            b"template\nold\n",
            id="underscore",
        ),
        pytest.param(  # C3: Shared word, expect one copy and all comments
            {
                "ignore-words.txt": b";; units\nfirst\nshared",
                "ignore_words.txt": b"shared\r\n\r\n\r\n;; units\r\nlast",
            },
            b";; units\nfirst\nshared\n\r\n\r\n;; units\r\nlast",
            id="both-names",
        ),
        pytest.param(  # C4: Identical lists, expect one copy
            {
                "ignore-words.txt": b"mater\n\nfro\n",
                "ignore_words.txt": b"mater\n\nfro\n",
            },
            b"mater\n\nfro\n",
            id="same-defaults",
        ),
        pytest.param(  # C5: Shared defaults, expect only new entries added
            {
                "ignore-words.txt": b"mater\n\nfro\n",
                "ignore_words.txt": b"mater\n\nfro\n\n;; units\nangstrom\n",
            },
            b"mater\n\nfro\n\n;; units\nangstrom\n",
            id="defaults-and-custom-words",
        ),
    ],
)
def test_update_codespell(
    old_files, expected_ignore_words, post_gen_project, tmp_path, mocker
):
    project = tmp_path / "demo"
    original = tmp_path / ".codespell"
    generated = project / ".codespell"
    original.mkdir()
    generated.mkdir(parents=True)
    (project / "docs").mkdir()
    for name, content in old_files.items():
        (original / name).write_bytes(content)
    (original / "ignore_lines.txt").write_bytes(b"project line\n")
    (generated / "ignore-words.txt").write_bytes(b"template\n")
    (generated / "ignore-lines.txt").write_bytes(b"template\n")
    mocker.patch("pathlib.Path.cwd", return_value=project)

    post_gen_project.update_package("demo", "demo")

    assert (
        generated / "ignore-words.txt"
    ).read_bytes() == expected_ignore_words
    assert (
        generated / "ignore-lines.txt"
    ).read_bytes() == b"template\nproject line\n"
    assert not list(generated.glob("ignore_*.txt"))
    for name, content in old_files.items():
        assert (original / name).read_bytes() == content


@pytest.mark.needs_repository
@pytest.mark.parametrize(
    "app_files, settings, expected_scripts",
    [
        # Test that the console script points to an existing project app.
        pytest.param(  # C1: No app or docs, expect neither to be added
            [],
            "",
            {},
            id="no-app-no-docs",
        ),
        pytest.param(  # C2: Deleted app, expect its script removed
            [],
            '[project.scripts]\ndemo-pkg = "demo_pkg.demo_pkg_app:main"',
            {},
            id="removed-app",
        ),
        pytest.param(  # C3: Legacy target, expect the correct app name
            ["demo_pkg_app.py"],
            '[project.scripts]\ndemo-pkg = "demo_pkg.app:main"',
            {"demo-pkg": "demo_pkg.demo_pkg_app:main"},
            id="legacy-entry",
        ),
        pytest.param(  # C4: App without a script, expect the template entry
            ["demo_pkg_app.py"],
            "",
            {"demo-pkg": "demo_pkg.demo_pkg_app:main"},
            id="existing-template-app",
        ),
    ],
)
def test_update_app_entries(
    app_files, settings, expected_scripts, tmp_path, mocker, post_gen_project
):
    package = Path("src/demo_pkg")
    (tmp_path / package).mkdir(parents=True)
    for name in app_files:
        (tmp_path / package / name).write_bytes(b"# Project app")
    (tmp_path / "pyproject.toml").write_text(settings, encoding="utf-8")

    project = Path(
        cookiecutter(
            str(Path(__file__).resolve().parents[1]),
            no_input=True,
            extra_context={"project_name": "demo-pkg"},
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
        )
    )
    mocker.patch("pathlib.Path.cwd", return_value=project)
    post_gen_project.update_package("demo-pkg", "demo_pkg")

    with (project / "pyproject.toml").open("rb") as stream:
        config = tomllib.load(stream)
    codespell = config["tool"]["codespell"]
    assert config["project"].get("scripts", {}) == expected_scripts
    assert codespell["ignore-words"] == ".codespell/ignore-words.txt"
    assert codespell["exclude-file"] == ".codespell/ignore-lines.txt"
    assert not (project / "docs").exists()
    assert (project / package / "demo_pkg_app.py").exists() == (
        "demo_pkg_app.py" in app_files
    )
    for name in app_files:
        assert (project / package / name).read_bytes() == b"# Project app"


@pytest.mark.parametrize(
    "template, expected_toml",
    [
        # Test removal of the template script when the project has no app.
        pytest.param(  # C1: No scripts section, expect no change
            '[project]\nname = "demo"\n',
            '[project]\nname = "demo"\n',
            id="missing-scripts-section",
        ),
        pytest.param(  # C2: No blank line, expect the next table kept
            '[project.scripts]\ndemo = "demo:main"\n[tool.codespell]\n',
            "[tool.codespell]\n",
            id="adjacent-table",
        ),
        pytest.param(  # C3: Scripts last, expect only that table removed
            '[project]\n[project.scripts]\ndemo = "demo:main"',
            "[project]\n",
            id="scripts-at-end",
        ),
    ],
)
def test_update_scripts_section(
    template, expected_toml, post_gen_project, tmp_path, mocker
):
    project = tmp_path / "demo"
    (project / "docs").mkdir(parents=True)
    pyproject = project / "pyproject.toml"
    pyproject.write_text(template, encoding="utf-8")
    mocker.patch("pathlib.Path.cwd", return_value=project)

    post_gen_project.update_package("demo", "demo")

    assert pyproject.read_text(encoding="utf-8") == expected_toml


@pytest.mark.parametrize(
    "old_agent_files, expected_claude_md",
    [
        # Test the agent instruction files after update_package, where the
        # template supplies AGENTS.md and a CLAUDE.md that imports it
        # C1: No CLAUDE.md in the old project, expect the template CLAUDE.md
        pytest.param({}, "@AGENTS.md\n", id="no-old-claude-md"),
        pytest.param(  # C2: Old CLAUDE.md lacks the import, expect it added
            {"CLAUDE.md": "Use tabs.\n"},
            "@AGENTS.md\n\nUse tabs.\n",
            id="import-added",
        ),
        pytest.param(  # C3: Old CLAUDE.md has the import, expect no change
            {"CLAUDE.md": "Use tabs.\n\n@AGENTS.md\n"},
            "Use tabs.\n\n@AGENTS.md\n",
            id="import-present",
        ),
        pytest.param(  # C4: Old AGENTS.md too, expect the template AGENTS.md
            {"AGENTS.md": "Old standards.\n", "CLAUDE.md": "Use tabs.\n"},
            "@AGENTS.md\n\nUse tabs.\n",
            id="old-agents-md-replaced",
        ),
    ],
)
def test_update_package_agent_instructions(
    old_agent_files, expected_claude_md, tmp_path, mocker
):
    spec = importlib.util.spec_from_file_location(
        "post_gen_project",
        Path(__file__).parents[1] / "hooks" / "post_gen_project.py",
    )
    post_gen_project = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(post_gen_project)
    old_package_dir = tmp_path / "my_package"
    new_package_dir = old_package_dir / "my_package"
    new_package_files = {
        "AGENTS.md": "New standards.\n",
        "CLAUDE.md": "@AGENTS.md\n",
        "docs/source/api/my_package.example_package.rst": "",
        "docs/source/getting-started.rst": "",
        "tests/test_functions.py": "",
        "docs/source/img/scikit-package-logo-text.png": "",
        "docs/source/snippets/example-table.rst": "",
        "src/my_package/functions.py": "",
    }
    for file_name, file_content in new_package_files.items():
        file_path = new_package_dir / file_name
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(file_content)
    for file_name, file_content in old_agent_files.items():
        (old_package_dir / file_name).write_text(file_content)
    mocker.patch("pathlib.Path.cwd", return_value=new_package_dir)
    post_gen_project.update_package(
        github_repo_name="my_package", package_dir_name="my_package"
    )
    actual_claude_md = (new_package_dir / "CLAUDE.md").read_text()
    actual_agents_md = (new_package_dir / "AGENTS.md").read_text()
    expected_agents_md = "New standards.\n"
    assert actual_claude_md == expected_claude_md
    assert actual_agents_md == expected_agents_md
