import subprocess

import pytest
from cookiecutter.utils import rmtree

from scikit_package.utils import cookie

REPO_URL = "https://github.com/scikit-package/scikit-package"


def _git(cwd, *args):
    """Run a git command and return its output."""
    return subprocess.check_output(
        [
            "git",
            "-c",
            "user.name=Tester",
            "-c",
            "user.email=tester@example.org",
            *args,
        ],
        cwd=cwd,
        text=True,
        stderr=subprocess.STDOUT,
    ).strip()


@pytest.fixture
def cached_template(tmp_path, mocker):
    """Make a cached template that is a clone of a repository with two
    releases, and return its path and the commit of each release.

    The cached template is a checkout of the older release, 1.0.0. The
    requested release is 2.0.0.
    """
    remote = tmp_path / "remote" / "scikit-package"
    remote.mkdir(parents=True)
    _git(remote, "init", "-b", "main")
    commits = {}
    for release in ["1.0.0", "2.0.0"]:
        (remote / "cookiecutter.json").write_text(
            f'{{"release": "{release}"}}'
        )
        _git(remote, "add", "--all")
        _git(remote, "commit", "-m", release)
        _git(remote, "tag", release)
        commits[release] = _git(remote, "rev-parse", "HEAD")
    cookiecutters_dir = tmp_path / "cookiecutters"
    cookiecutters_dir.mkdir()
    _git(cookiecutters_dir, "clone", str(remote))
    template_dir = cookiecutters_dir / "scikit-package"
    _git(template_dir, "checkout", "1.0.0")

    mocker.patch(
        "scikit_package.utils.cookie.get_user_config",
        return_value={
            "cookiecutters_dir": str(cookiecutters_dir),
            "abbreviations": {},
        },
    )
    # No settings are saved in the current directory.
    mocker.patch(
        "scikit_package.utils.cookie.io.proj_config_file",
        tmp_path / "no-cookiecutter.json",
    )

    def get(url, timeout):
        # The commit of the requested release, then its cookiecutter.json.
        if url.startswith("https://api.github.com/"):
            return mocker.Mock(json=lambda: {"sha": commits["2.0.0"]})
        return mocker.Mock(json=lambda: {})

    mocker.patch("scikit_package.utils.cookie.requests.get", side_effect=get)
    return template_dir, commits


@pytest.mark.parametrize(
    "cached_release, expected_is_kept",
    [
        # Check the cached template before release 2.0.0 is used.
        # C1: the cached template is a clean checkout of release 2.0.0,
        #   expect it to be kept.
        pytest.param("2.0.0", True, id="requested-release-kept"),
        # C2: the cached template is a clean checkout of the older release
        #   1.0.0, expect it to be removed, so that cookiecutter downloads
        #   release 2.0.0 and can't reuse the old template.
        pytest.param("1.0.0", False, id="older-release-removed"),
    ],
)
def test_check_repo_template_cached_release(
    cached_release, expected_is_kept, cached_template, capsys
):
    template_dir, _ = cached_template
    _git(template_dir, "checkout", cached_release)

    cookie._check_repo_template(REPO_URL, "2.0.0")

    actual_is_kept = template_dir.exists()
    assert actual_is_kept == expected_is_kept
    actual_message = capsys.readouterr().out
    expected_message = (
        ""
        if expected_is_kept
        else f"> The cached template at {template_dir} was from another "
        "release and has been removed. Release 2.0.0 is downloaded "
        "instead.\n"
    )
    assert actual_message == expected_message


@pytest.mark.parametrize(
    "local_change",
    [
        # The cached template is from the older release 1.0.0 and holds
        # work that is not on GitHub. Expect it to be kept, and a message
        # that says what to do.
        # C1: a file was edited and not committed.
        pytest.param("uncommitted-edit", id="uncommitted-edit"),
        # C2: a commit was made that is on no remote branch.
        pytest.param("local-commit", id="local-commit"),
        # C3: the folder is not a git repository.
        pytest.param("not-a-repository", id="not-a-repository"),
    ],
)
def test_check_repo_template_cached_with_local_changes(
    local_change, cached_template
):
    template_dir, _ = cached_template
    if local_change == "not-a-repository":
        rmtree(template_dir / ".git")
    else:
        (template_dir / "notes.txt").write_text("My own notes.")
    if local_change == "local-commit":
        _git(template_dir, "add", "--all")
        _git(template_dir, "commit", "-m", "my own change")

    with pytest.raises(SystemExit) as excinfo:
        cookie._check_repo_template(REPO_URL, "2.0.0")

    actual_error = str(excinfo.value)
    expected_error = (
        f"Error: The cached template at {template_dir} is not release 2.0.0 "
        "and holds changes that are not on GitHub, so it was not replaced. "
        "Please delete this folder, or move it elsewhere to keep the "
        "changes, and run the command again."
    )
    assert actual_error == expected_error
    assert template_dir.exists()


def test_check_repo_template_without_cached_template(cached_template, capsys):
    # C1: there is no cached template, expect the check to pass without
    #   a message.
    template_dir, _ = cached_template
    rmtree(template_dir)

    cookie._check_repo_template(REPO_URL, "2.0.0")

    assert capsys.readouterr().out == ""


def test_check_repo_template_local_override(cached_template, mocker):
    # C1: the template is replaced by a local checkout through a
    #   cookiecutter abbreviation, and the checkout is not release 2.0.0,
    #   expect it to be kept and a message to select the release.
    template_dir, _ = cached_template
    mocker.patch(
        "scikit_package.utils.cookie.expand_abbreviations",
        return_value=str(template_dir),
    )

    with pytest.raises(SystemExit) as excinfo:
        cookie._check_repo_template(REPO_URL, "2.0.0")

    actual_error = str(excinfo.value)
    expected_error = (
        f"Error: The local template override at {template_dir} is not a "
        "clean checkout of release 2.0.0. Please select a clean checkout of "
        "that release."
    )
    assert actual_error == expected_error
    assert template_dir.exists()
