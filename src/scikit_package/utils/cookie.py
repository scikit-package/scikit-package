import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import requests
from cookiecutter.config import get_user_config
from cookiecutter.exceptions import CookiecutterException
from cookiecutter.repository import expand_abbreviations
from cookiecutter.utils import rmtree

from scikit_package.utils import io, pypi

# A credit such as "contributors to the diffpy.utils project" at the end of
# the contributors, in any case and with any spelling of the project name.
PROJECT_CREDIT = re.compile(
    r"\bcontributors\s+to\s+(the\s+)?\S.*\s+project\.?\s*$", re.IGNORECASE
)


def run(repo_url=None, update=False, template_path=None):
    """Run cookiecutter with optional config file.

    Run the latest release of the GitHub template at ``repo_url``, or,
    if ``template_path`` is given, the local template at that path as it
    is on disk.
    """
    config_cmd = [f"_is_skpkg_update={'Yes' if update else 'No'}"]
    if template_path is not None:
        _run_local(template_path, config_cmd)
    else:
        _run_repo(repo_url, config_cmd)


def _run_local(template_path, config_cmd):
    """Run cookiecutter with a local template.

    The release and the cached copy of the template are not checked. The
    settings saved in the project are.
    """
    if not Path(template_path).expanduser().is_dir():
        raise SystemExit(
            f"Couldn't find {template_path}. Please verify the template "
            "path and try again."
        )
    settings = _check_local_template(template_path)
    print(f"> The local template at {template_path} is used.")
    try:
        cmd = [sys.executable, "-m", "cookiecutter", str(template_path)]
        cmd.extend(io.get_config_cmd(extra_context=settings))
        cmd.extend(config_cmd)
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Failed to run scikit-package for the following reason: {e}")


def _run_repo(repo_url, config_cmd):
    """Run cookiecutter with the latest release of a GitHub template."""
    username_or_orgname = repo_url.split("/")[3]
    repo_name = repo_url.split("/")[4]
    tag = io.get_latest_release_tag(username_or_orgname, repo_name)
    settings = _check_repo_template(repo_url, tag)
    if repo_name == "scikit-package-conda-forge":
        package_name = input(
            "Enter the package name to check whether it's available on PyPI: "
        )
        pypi.check_pypi_package_exists(package_name)
    print(f"> The latest release version of {tag} of {repo_name} is used.")
    try:
        cmd = [sys.executable, "-m", "cookiecutter", repo_url]
        cmd.extend(["--checkout", tag])
        cmd.extend(io.get_config_cmd(extra_context=settings))
        cmd.extend(config_cmd)
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Failed to run scikit-package for the following reason: {e}")


def _check_local_template(template_path):
    """Check the saved project configuration against a local
    template."""
    if not io.proj_config_file.exists():
        return {}
    template_file = (
        Path(template_path).expanduser() / io.SKPKG_PROJ_CONFIG_FILE
    )
    if not template_file.is_file():
        raise SystemExit(
            f"Couldn't find {io.SKPKG_PROJ_CONFIG_FILE} in {template_path}. "
            "Please give the path to the top folder of the template, where "
            f"{io.SKPKG_PROJ_CONFIG_FILE} is."
        )
    try:
        template = json.loads(template_file.read_text(encoding="utf-8"))
        return _check_project_config(template)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Error: {error}") from None


def _check_repo_template(repo_url, tag):
    """Check the cached template and saved project configuration."""
    owner, repo = repo_url.split("/")[3:5]

    try:
        config = get_user_config(
            config_file=(
                str(io.config_file) if io.config_file.exists() else None
            )
        )
        reference = expand_abbreviations(repo_url, config["abbreviations"])

        is_cached = reference == repo_url
        if is_cached:
            template_dir = Path(config["cookiecutters_dir"]) / repo
        else:
            candidates = [
                Path(reference),
                Path(config["cookiecutters_dir"]) / reference,
            ]
            template_dir = next(
                (
                    path
                    for path in candidates
                    if (path / "cookiecutter.json").is_file()
                ),
                None,
            )
            if template_dir is None:
                raise ValueError(
                    "Cannot verify the configured template override. "
                    "Use the official repository URL or a local "
                    "Git checkout."
                )

        if template_dir.exists() and is_cached:
            _remove_outdated_cached_template(template_dir, owner, repo, tag)
        elif template_dir.exists():
            _check_template_release(template_dir, owner, repo, tag)

        response = requests.get(
            f"https://raw.githubusercontent.com/{owner}/{repo}/"
            f"{quote(tag, safe='')}/cookiecutter.json",
            timeout=10,
        )
        response.raise_for_status()
        return _check_project_config(response.json())

    except (
        CookiecutterException,
        OSError,
        ValueError,
        requests.RequestException,
        subprocess.CalledProcessError,
    ) as error:
        raise SystemExit(f"Error: {error}") from None


SCHEMA_KEY = "_skpkg_schema_version"


def _is_release_checkout(template_dir, owner, repo, tag):
    """Return whether the template is a clean checkout of the release,
    and whether it has uncommitted changes."""
    response = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/commits/"
        f"{quote(tag, safe='')}",
        timeout=10,
    )
    response.raise_for_status()
    expected_commit = response.json()["sha"]

    actual_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd=template_dir,
        text=True,
    ).strip()
    changes = subprocess.check_output(
        ["git", "status", "--porcelain"],
        cwd=template_dir,
        text=True,
    ).strip()
    has_changes = bool(changes)
    is_release = actual_commit == expected_commit and not has_changes
    return is_release, has_changes


def _check_template_release(template_dir, owner, repo, tag):
    """Check the local template override against the requested
    release."""
    is_release, _ = _is_release_checkout(template_dir, owner, repo, tag)
    if not is_release:
        raise ValueError(
            f"The local template override at {template_dir} is not a clean "
            f"checkout of release {tag}. Please select a clean checkout of "
            "that release."
        )


def _remove_outdated_cached_template(template_dir, owner, repo, tag):
    """Remove the cached template if it is from another release.

    Cookiecutter then downloads the requested release. It would
    otherwise offer to reuse the cached template as it is. A cached
    template with uncommitted changes, or with commits that are not on
    GitHub, is not removed.
    """
    try:
        is_release, has_changes = _is_release_checkout(
            template_dir, owner, repo, tag
        )
        if is_release:
            return
        remote_refs = subprocess.check_output(
            ["git", "branch", "--remotes", "--contains", "HEAD"],
            cwd=template_dir,
            text=True,
        ).strip()
    except subprocess.CalledProcessError:
        has_changes, remote_refs = True, ""
    if has_changes or not remote_refs:
        raise ValueError(
            f"The cached template at {template_dir} is not release {tag} "
            "and holds changes that are not on GitHub, so it was not "
            "replaced. Please delete this folder, or move it elsewhere to "
            "keep the changes, and run the command again."
        )
    rmtree(template_dir)
    print(
        f"> The cached template at {template_dir} was from another release "
        f"and has been removed. Release {tag} is downloaded instead."
    )


def _pair_contacts(settings, name_key, email_key):
    """Pair the names and emails saved in two legacy fields."""
    names = settings.pop(name_key)
    emails = settings.pop(email_key, "")
    if not isinstance(names, str) or not isinstance(emails, str):
        raise ValueError(
            f"Please use text for {name_key} and {email_key} "
            "in cookiecutter.json."
        )
    # Only the plural fields use commas to separate people.
    names = names.split(",") if name_key.endswith("_names") else [names]
    names = [name.strip() for name in names]
    emails = emails.split(",") if emails.strip() else [""] * len(names)
    emails = [email.strip() for email in emails]
    if len(names) != len(emails) or not all(names):
        raise ValueError(
            f"Please match {name_key} and {email_key} in cookiecutter.json. "
            "Leave an empty entry for each missing email."
        )
    if any(email and "@" not in email for email in emails):
        raise ValueError(
            f"Please check the addresses in {email_key} in cookiecutter.json."
        )
    return "; ".join(
        f"{name}, {email}" if email else name
        for name, email in zip(names, emails)
    )


def _adapt_project_config(settings, template):
    """Convert saved contacts without changing the original file."""
    username = "authorized_maintainer_github_username"
    if not {SCHEMA_KEY, "authors", "maintainers", username} <= template.keys():
        return
    old_logins = ("maintainer_github_username", "maintainer_github_usernames")
    if settings.keys().isdisjoint(
        ("maintainer_name", "maintainer_names", "author_names", *old_logins)
    ):
        return
    for field, names, emails in (
        ("authors", "author_names", "author_emails"),
        ("maintainers", "maintainer_names", "maintainer_emails"),
        ("maintainers", "maintainer_name", "maintainer_email"),
    ):
        if names in settings and field not in settings:
            settings[field] = _pair_contacts(settings, names, emails)
    if "maintainers" in settings:
        settings.setdefault("authors", settings["maintainers"])
    for key in old_logins:
        if key in settings and username not in settings:
            settings[username] = settings.pop(key)
    login = settings.get(username, "")
    if not isinstance(login, str) or "," in login or ";" in login:
        print(
            f"> Please choose one GitHub username from {login!r} "
            f"at the {username} prompt.",
            flush=True,
        )
        login = ""
    settings[username] = login.strip()
    settings.setdefault(SCHEMA_KEY, template[SCHEMA_KEY])


def _check_project_config(template):
    """Check saved settings against the released template."""
    expected_version = template.get(SCHEMA_KEY)

    if not io.proj_config_file.exists():
        return {}

    settings = io.read_skpkg_config(io.proj_config_file)
    if not isinstance(settings, dict):
        raise ValueError("cookiecutter.json must contain a JSON object.")

    if expected_version is None and SCHEMA_KEY not in settings:
        return settings

    if settings.get(SCHEMA_KEY, expected_version) == expected_version:
        _adapt_project_config(settings, template)
    unsupported = sorted(set(settings) - set(template))
    if unsupported:
        raise ValueError(
            "cookiecutter.json contains unsupported fields: "
            f"{', '.join(unsupported)}. Update these settings to the "
            "current format before continuing."
        )

    actual_version = settings.get(SCHEMA_KEY)
    if actual_version != expected_version:
        raise ValueError(
            "Your cookiecutter.json is incompatible with the current "
            "scikit-package template. Please update this file to match "
            "the latest supported configuration format and try again."
        )

    # Saved names override the template default. Keep the project name
    # dynamic until the user answers the first prompt.
    names = settings.get("contributors")
    if isinstance(names, str) and "cookiecutter.project_name" in template.get(
        "contributors", ""
    ):
        default = _contributors_default(names, settings.get("project_name"))
        if default is None:
            del settings["contributors"]
        else:
            settings["contributors"] = default

    return settings


def _contributors_default(names, project):
    """Return the saved contributors to show at the prompt.

    Return None when the saved contributors name nobody, so that the
    default of the template is shown.
    """
    standard = "contributors to the {{ cookiecutter.project_name }} project"
    credit = PROJECT_CREDIT.search(names)
    if not names.strip() or (credit and not names[: credit.start()].strip()):
        return None
    suffix = f"contributors to the {project} project"
    if names.endswith(suffix):
        return names.removesuffix(suffix) + standard
    if credit:
        # The names already end with a credit. Keep it as it was written.
        return names
    return names + (", and " if "," in names else " and ") + standard
