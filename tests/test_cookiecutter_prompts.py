import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from click import ClickException
from cookiecutter.main import cookiecutter

from scikit_package.utils.cookie import SCHEMA_KEY

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "answers, expected_last_prompt, expected_error",
    [
        # C1: Omit the comma between an author's name and email.
        # Expected: Stop at authors, before asking about maintainers.
        pytest.param(
            {"authors": "Alice alice@example.org"},
            "authors",
            "authors: Use 'Name, email' or 'Name'. "
            "Separate people with semicolons.",
            id="missing-author-comma",
        ),
        # C2: Enter a maintainer with an incomplete email address.
        # Expected: Stop at maintainers, before asking for usernames.
        pytest.param(
            {"maintainers": "Alice, alice@"},
            "maintainers",
            "maintainers: Use 'Name, email' or 'Name'. "
            "Separate people with semicolons.",
            id="incomplete-maintainer-email",
        ),
        # C3: Enter multiple GitHub usernames.
        # Expected: Raise ClickException at the release username prompt,
        # before asking for the security contact or creating a directory.
        pytest.param(
            {"authorized_maintainer_github_username": "alice, bob"},
            "authorized_maintainer_github_username",
            "authorized_maintainer_github_username: Enter exactly "
            "one GitHub username, without @, spaces, commas, "
            "or semicolons.",
            id="multiple-release-usernames",
        ),
        # C4: Enter a security contact without an email address.
        # Expected: Stop at the contact before asking for the project name.
        pytest.param(
            {"security_contact": "Alice"},
            "security_contact",
            "security_contact: Enter one name and email address, "
            "e.g., Jane Smith, security@example.org.",
            id="missing-security-email",
        ),
        # C5: Enter a malformed security email.
        # Expected: Stop at the contact without creating a project.
        pytest.param(
            {"security_contact": "Alice, alice@"},
            "security_contact",
            "security_contact: Enter one name and email address, "
            "e.g., Jane Smith, security@example.org.",
            id="invalid-security-email",
        ),
    ],
)
def test_invalid_answers_stop_cookiecutter_prompts(
    answers, expected_last_prompt, expected_error, tmp_path, mocker
):
    output_dir = tmp_path / "output"

    def answer(name, default, *_args):
        return answers.get(name, default)

    prompt = mocker.patch(
        "cookiecutter.prompt.read_user_variable", side_effect=answer
    )

    with pytest.raises(ClickException) as excinfo:
        cookiecutter(
            str(REPO_ROOT),
            output_dir=str(output_dir),
            default_config={"replay_dir": str(tmp_path / "replay")},
            accept_hooks=False,
        )

    actual_error = str(excinfo.value)
    actual_last_prompt = prompt.call_args.args[0]
    actual_output_created = output_dir.exists()
    expected_output_created = False
    assert actual_error == expected_error
    assert actual_last_prompt == expected_last_prompt
    assert actual_output_created == expected_output_created


@pytest.mark.parametrize(
    "contacts, expected_people, expected_enforcement",
    [
        # C1: Enter two authors, then press Enter for maintainers.
        # Expected: Reuse both contacts with emails and save the supplied
        # authorized GitHub username.
        pytest.param(
            "Alice, alice@example.org; Bob, bob@example.org",
            [
                {"name": "Alice", "email": "alice@example.org"},
                {"name": "Bob", "email": "bob@example.org"},
            ],
            "enforcement at alice@example.org, bob@example.org.",
            id="plain-emails",
        ),
        # C2: Give an email for only the first person.
        # Expected: Reuse both contacts, include only the available email,
        # and save the supplied authorized GitHub username.
        pytest.param(
            "Alice, alice@example.org; Bob",
            [{"name": "Alice", "email": "alice@example.org"}, {"name": "Bob"}],
            "enforcement at alice@example.org.",
            id="mixed-optional-emails",
        ),
        # C3: Enter names only, then press Enter for maintainers.
        # Expected: Save both names without emails and the supplied authorized
        # GitHub username, without an empty contact-email clause.
        pytest.param(
            "Alice; Bob",
            [{"name": "Alice"}, {"name": "Bob"}],
            "enforcement. All complaints",
            id="names-only",
        ),
    ],
)
def test_valid_answers_generate_project_settings(
    contacts, expected_people, expected_enforcement, tmp_path
):
    output_dir = tmp_path / "output"
    expected_project = output_dir / "example-package"
    expected_username = "release-user"
    config = tmp_path / "cookiecutter.json"
    config.write_text(
        json.dumps({"replay_dir": str(tmp_path / "replay")}), encoding="utf-8"
    )
    # Keep raw Jinja template rendering outside pytest's coverage process.
    subprocess.run(
        [
            sys.executable,
            "-m",
            "cookiecutter",
            str(REPO_ROOT),
            "--output-dir",
            str(output_dir),
            "--config-file",
            str(config),
            "--accept-hooks",
            "no",
        ],
        cwd=tmp_path,
        check=True,
        input=f"{expected_project.name}\n{contacts}\n\n{expected_username}"
        + "\n" * 14,
        text=True,
    )
    actual_projects = list(output_dir.iterdir())
    expected_projects = [expected_project]
    saved_settings = json.loads(
        (expected_project / "cookiecutter.json").read_text(encoding="utf-8")
    )
    actual_internal_settings = [
        key for key in saved_settings if key.startswith("_")
    ]
    template_settings = json.loads(
        (REPO_ROOT / "cookiecutter.json").read_text(encoding="utf-8")
    )

    expected_internal_settings = [SCHEMA_KEY]
    expected_schema_version = template_settings[SCHEMA_KEY]
    actual_schema_version = saved_settings[SCHEMA_KEY]

    assert actual_schema_version == expected_schema_version
    assert actual_projects == expected_projects
    assert actual_internal_settings == expected_internal_settings
    assert saved_settings["authors"] == contacts
    assert saved_settings["maintainers"] == contacts
    actual_username = saved_settings["authorized_maintainer_github_username"]
    assert actual_username == expected_username
    metadata = tomllib.loads(
        (expected_project / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    assert metadata["authors"] == expected_people
    assert metadata["maintainers"] == expected_people
    actual_enforcement = " ".join(
        (expected_project / "CODE-OF-CONDUCT.rst").read_text().split()
    )
    assert expected_enforcement in actual_enforcement


@pytest.mark.parametrize(
    "settings, expected_contributors, expected_holders",
    [
        # C1: Accept the defaults, expect the author and project in both.
        pytest.param(
            {},
            "Alice and contributors to the example-package project",
            "Alice and contributors to the example-package project",
            id="author-and-project",
        ),
        # C2: Credit a group, expect the license to still use the authors.
        pytest.param(
            {"authors": "Alice, a@example.org; Bob", "contributors": "Team"},
            "Team and contributors to the example-package project",
            "Alice, Bob, and contributors to the example-package project",
            id="separate-contributors",
        ),
        # C3: Supply a copyright holder, expect the exact name to be kept.
        pytest.param(
            {"license_holders": "Example University"},
            "Alice and contributors to the example-package project",
            "Example University",
            id="custom-license-holders",
        ),
        # C4: A comma in one author's name, expect one person in both credits.
        pytest.param(
            {"authors": "Doe, Jane, jane@example.org"},
            "Doe, Jane and contributors to the example-package project",
            "Doe, Jane and contributors to the example-package project",
            id="comma-in-author-name",
        ),
    ],
)
def test_generated_project_credits(
    settings, expected_contributors, expected_holders, tmp_path
):
    project = Path(
        cookiecutter(
            str(REPO_ROOT),
            no_input=True,
            extra_context={
                "project_name": "example-package",
                "authors": "Alice, a@example.org",
                **settings,
            },
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
            accept_hooks=False,
        )
    )
    saved = json.loads((project / "cookiecutter.json").read_text("utf-8"))
    # Only save the names so that an update adds the project credit once.
    assert "contributors to the" not in saved["contributors"]
    assert saved["license_holders"] == expected_holders
    authors = (project / "AUTHORS.rst").read_text(encoding="utf-8")
    license_text = (project / "LICENSE.rst").read_text(encoding="utf-8")
    assert expected_contributors in authors.splitlines()
    assert expected_holders in license_text


@pytest.mark.parametrize(
    "settings, expected_contact, expected_recipient",
    [
        # C1: The first maintainer has no email address.
        # Expected: Use the next maintainer with an email before any author.
        pytest.param(
            {"maintainers": "Alice; Bob, bob@example.org"},
            "Bob, bob@example.org",
            "Bob <bob@example.org>",
            id="first-reachable-maintainer",
        ),
        # C2: No maintainer has an email address.
        # Expected: Use the first author with an email address.
        pytest.param(
            {"maintainers": "Bob"},
            "Alice, alice@example.org",
            "Alice <alice@example.org>",
            id="author-fallback",
        ),
        # C3: Specify a separate contact for vulnerability reports.
        # Expected: Save the name as entered and publish the supplied email.
        pytest.param(
            {"security_contact": "Zoë Müller, security@example.org"},
            "Zoë Müller, security@example.org",
            "Zoë Müller <security@example.org>",
            id="custom-security-contact",
        ),
        # C4: No one supplies an email address.
        # Expected: Keep reporting instructions without an empty address.
        pytest.param(
            {"authors": "Alice", "maintainers": "Bob"},
            "",
            "the maintainers",
            id="no-security-email",
        ),
    ],
)
def test_generated_security_policy(
    settings, expected_contact, expected_recipient, tmp_path
):
    project = Path(
        cookiecutter(
            str(REPO_ROOT),
            no_input=True,
            extra_context={
                "authors": "Alice, alice@example.org",
                "project_name": "example-package",
                "github_username_or_orgname": "example-org",
                "github_repo_name": "example-repo",
                **settings,
            },
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
            accept_hooks=False,
        )
    )
    actual_policy = (project / "SECURITY.md").read_text(encoding="utf-8")
    saved_text = (project / "cookiecutter.json").read_text(encoding="utf-8")
    saved_settings = json.loads(saved_text)
    expected_url = (
        "https://github.com/example-org/example-repo/security/advisories/new"
    )
    assert expected_url in actual_policy
    assert "`example-package`" in actual_policy
    assert f"contact {expected_recipient}" in actual_policy
    assert saved_settings["security_contact"] == expected_contact
    assert expected_contact in saved_text
