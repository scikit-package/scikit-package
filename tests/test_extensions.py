import importlib
import tomllib
from pathlib import Path

import pytest
from click import ClickException
from jinja2 import Environment

spec = importlib.util.spec_from_file_location(
    "local_extensions",
    Path(__file__).parents[1] / "hooks" / "local_extensions.py",
)
local_extensions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local_extensions)
extended_env = Environment(
    extensions=[local_extensions.people_contact_info_Extension]
)


@pytest.mark.parametrize(
    "contacts, expected_output",
    [
        # single author, expect return str with the form of
        #   a list with one dict
        (
            "Alice, alice@email.com",
            ("[\n" "  {name='Alice', email='alice@email.com'},\n" "]"),
        ),
        # multiple authors, expect return str with the form of
        #   a list with multiple dicts
        (
            "Alice, alice@email.com; Bob, bob@email.com; "
            "Charlie, charlie@email.com",
            (
                "[\n"
                "  {name='Alice', email='alice@email.com'},\n"
                "  {name='Bob', email='bob@email.com'},\n"
                "  {name='Charlie', email='charlie@email.com'},\n"
                "]"
            ),
        ),
        # C3: Omit the space after the comma, expect the same metadata.
        (
            "Alice,alice@email.com",
            "[{name='Alice', email='alice@email.com'}]",
        ),
        # C4: Omit one email and include punctuation in the name.
        # Expected: Omit that email field and preserve both contacts.
        (
            "Doe, Jane; Bob, bob@email.com",
            "[{name='Doe, Jane'}, {name='Bob', email='bob@email.com'}]",
        ),
        # C5: Commas in a name, expect only the last one to precede email.
        pytest.param(
            "Doe, Jane, jane@email.com; Bob,bob@email.com",
            "[{name='Doe, Jane', email='jane@email.com'}, "
            "{name='Bob', email='bob@email.com'}]",
            id="comma-before-email",
        ),
    ],
)
def test_expand_to_dict_with_name(contacts, expected_output):

    template = extended_env.from_string(
        "{{ contacts | expand_to_dict_with_email }}"
    )
    actual_output = template.render(contacts=contacts)
    assert tomllib.loads("people = " + actual_output) == tomllib.loads(
        "people = " + expected_output
    )


@pytest.mark.parametrize(
    "contacts",
    [
        # C1: Missing comma, expect the contact to be rejected.
        "Alice alice@email.com",
        # C2: Incomplete address, expect a domain after the @.
        "Alice, alice@",
        # C3: No name. Expected: Still require a name.
        "alice@email.com",
        # C4: Missing separator. Expected: Reject multiple emails in one entry.
        "Alice, alice@email.com Bob, bob@email.com",
        # C5: Empty entry. Expected: Still require a name.
        "",
    ],
)
def test_expand_to_dict_with_name_bad(contacts):
    template = extended_env.from_string(
        "{{ contacts | expand_to_dict_with_email }}"
    )
    with pytest.raises(KeyError) as excinfo:
        template.render(contacts=contacts)
    assert str(excinfo.value.args[0]) == (
        "Use 'Name, email' or 'Name'. Separate people with semicolons."
    )


@pytest.mark.parametrize(
    "contacts, expected_output",
    [
        # single author, expect return "Name (email)"
        ("Alice, alice@email.com", "Alice (alice@email.com)"),
        # two authors, expect return "Name1 (email1) and Name2 (email2)"
        (
            "Alice, alice@email.com; Bob, bob@email.com",
            "Alice (alice@email.com) and Bob (bob@email.com)",
        ),
        # multiple authors, expect return
        #   "Name1 (email1), ..., and Name3 (email3)"
        (
            "Alice, alice@email.com; Bob, bob@email.com; "
            "Charlie, charlie@email.com",
            (
                "Alice (alice@email.com), Bob (bob@email.com), "
                "and Charlie (charlie@email.com)"
            ),
        ),
        # C4: Mix names with and without emails.
        # Expected: Do not add empty parentheses for missing emails.
        ("Alice; Bob, bob@email.com", "Alice and Bob (bob@email.com)"),
        # C5: A name contains a comma.
        # Expected: Preserve it as one person's name.
        ("Doe, Jane", "Doe, Jane"),
    ],
)
def test_expand_to_str_with_email(contacts, expected_output):
    template = extended_env.from_string(
        "{{ contacts | expand_to_str_with_email }}"
    )
    actual_output = template.render(contacts=contacts)
    assert actual_output == expected_output


@pytest.mark.parametrize(
    "author_names, expected_output",
    [
        # single author, expect return the name
        ("Alice", "Alice"),
        # two authors, expect return "Name1 and Name2"
        ("Alice, Bob", "Alice and Bob"),
        # multiple authors, expect return "Name1, Name2, and Name3"
        ("Alice, Bob, Charlie", "Alice, Bob, and Charlie"),
    ],
)
def test_list_in_str(author_names, expected_output):
    template = extended_env.from_string("{{ author_names | list_in_str }}")
    actual_output = template.render(author_names=author_names)
    assert actual_output == expected_output


@pytest.mark.parametrize(
    "prefix, names, expected_credits",
    [
        # Test that file credits wrap only between names at column 79.
        pytest.param(  # C1: Short name, expect it beside the year
            "(c) 2026",
            "Simon Billinge",
            "# (c) 2026 Simon Billinge.",
            id="short-name",
        ),
        pytest.param(  # C2: Exactly 79 characters, expect one line
            "(c) 2026",
            "Timur Davis, Chris Farrow, Pavol Juhas, "
            "Simon Billinge, Anna García",
            "# (c) 2026 Timur Davis, Chris Farrow, Pavol Juhas, "
            "Simon Billinge, Anna García.",
            id="exactly-79",
        ),
        pytest.param(  # C3: 80 characters, expect the last name to wrap
            "(c) 2026",
            "Timur Davis, Chris Farrow, Pavol Juhas, "
            "Simon Billinge, Annie García",
            "# (c) 2026 Timur Davis, Chris Farrow, Pavol Juhas, "
            "Simon Billinge,\n# Annie García.",
            id="wrap-whole-name",
        ),
        pytest.param(  # C4: Long credit, expect the whole phrase to wrap
            "File coded by:",
            "Timur Davis, Chris Farrow, Pavol Juhas, "
            "and contributors to the diffpy.utils project",
            "# File coded by: Timur Davis, Chris Farrow, Pavol Juhas,"
            "\n# and contributors to the diffpy.utils project.",
            id="wrap-contributors",
        ),
    ],
)
def test_wrap_credits(prefix, names, expected_credits):
    template = extended_env.from_string("# {{ names | wrap_credits(prefix) }}")
    assert template.render(names=names, prefix=prefix) == expected_credits


@pytest.mark.parametrize(
    "username",
    [
        # C1: A single personal username.
        # Expected: Accept the login and return an empty string.
        pytest.param("alice", id="single-username"),
        # C2: A single username containing a hyphen.
        # Expected: Accept the hyphenated login and return an empty string.
        pytest.param("release-user", id="hyphenated-username"),
        # C3: A managed user's login can include an underscore.
        # Expected: Accept the managed-user login and return an empty string.
        pytest.param("mona-cat_octo", id="managed-username"),
    ],
)
def test_validate_single_github_username(username):
    template = extended_env.from_string(
        "{{ username | validate_single_github_username }}"
    )
    actual_output = template.render(username=username)
    expected_output = ""
    assert actual_output == expected_output


@pytest.mark.parametrize(
    "username",
    [
        # C1: Multiple usernames separated by a comma.
        # Expected: Raise ClickException and request exactly one username.
        pytest.param("alice, bob", id="comma-separated-usernames"),
        # C2: Multiple usernames separated by a semicolon.
        # Expected: Reject the multiple usernames with ClickException.
        pytest.param("alice;bob", id="semicolon-separated-usernames"),
        # C3: Multiple usernames separated by whitespace.
        # Expected: Reject the multiple usernames with ClickException.
        pytest.param("alice bob", id="space-separated-usernames"),
        # C4: A pasted mention rather than a bare username.
        # Expected: Raise ClickException and request a username without @.
        pytest.param("@alice", id="at-prefixed-username"),
        # C5: A profile URL rather than a bare username.
        # Expected: Reject the profile URL with ClickException.
        pytest.param("https://github.com/alice", id="profile-url"),
        # C6: No release username supplied.
        # Expected: Raise ClickException because a username is required.
        pytest.param("", id="empty-username"),
        # C7: A list instead of a single username.
        # Expected: Reject the list with ClickException; require one string.
        pytest.param(["alice", "bob"], id="username-list"),
    ],
)
def test_validate_single_github_username_bad(username):
    template = extended_env.from_string(
        "{{ username | validate_single_github_username }}"
    )
    with pytest.raises(ClickException) as excinfo:
        template.render(username=username)
    actual_error = str(excinfo.value)
    expected_error = (
        "authorized_maintainer_github_username: Enter exactly "
        "one GitHub username, without @, spaces, commas, or semicolons."
    )
    assert actual_error == expected_error


@pytest.mark.parametrize(
    "names, expected_names",
    [
        # Add the credit to the contributors of the diffpy.utils project
        # to the names that the user entered at the contributors prompt.
        # C1: two names without a credit, expect the credit to be added
        #   after "and".
        pytest.param(
            "Simon Billinge, Anthony Scopatz",
            "Simon Billinge, Anthony Scopatz, "
            "and contributors to the diffpy.utils project",
            id="names-only",
        ),
        # C2: one name without a credit, expect the credit to be added
        #   after "and" without a comma.
        pytest.param(
            "Simon Billinge",
            "Simon Billinge and contributors to the diffpy.utils project",
            id="one-name-only",
        ),
        # C3: names that end with the credit, expect no change.
        pytest.param(
            "Simon Billinge and contributors to the diffpy.utils project",
            "Simon Billinge and contributors to the diffpy.utils project",
            id="has-credit",
        ),
        # C4: names that end with a credit in which the project name is
        #   written in another case, expect no change.
        pytest.param(
            "Simon Billinge and contributors to the DiffPy.Utils project",
            "Simon Billinge and contributors to the DiffPy.Utils project",
            id="has-credit-in-other-case",
        ),
        # C5: names that end with a credit in other words, here a longer
        #   project name, no "the" and a capital letter, expect no change.
        pytest.param(
            "Simon Billinge and Contributors to DiffPy Utils project",
            "Simon Billinge and Contributors to DiffPy Utils project",
            id="has-credit-in-other-words",
        ),
    ],
)
def test_with_project_credit(names, expected_names):
    template = extended_env.from_string(
        "{{ names | with_project_credit('diffpy.utils') }}"
    )
    actual_names = template.render(names=names)
    assert actual_names == expected_names
