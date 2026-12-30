import json
import re

from click import ClickException
from jinja2.ext import Extension


def _split_contacts(contacts):
    error = "Use 'Name, email' or 'Name'. Separate people with semicolons."
    pairs = []
    for entry in contacts.split(";"):
        if "@" in entry and "," in entry:
            name, email = map(str.strip, entry.rsplit(",", 1))
        else:
            name, email = entry.strip(), None
        if not name or "@" in name or name.endswith(","):
            raise KeyError(error)
        if email and (
            email.count("@") != 1
            or not all(email.split("@"))
            or len(email.split()) != 1
        ):
            raise KeyError(error)
        pairs.append((name, email))
    return tuple(zip(*pairs))


# A credit such as "contributors to the diffpy.utils project" at the end of
# the contributors, in any case and with any spelling of the project name.
PROJECT_CREDIT = re.compile(
    r"\bcontributors\s+to\s+(the\s+)?\S.*\s+project\.?\s*$", re.IGNORECASE
)


class people_contact_info_Extension(Extension):
    def __init__(self, environment):
        super(people_contact_info_Extension, self).__init__(environment)
        environment.filters["expand_to_dict_with_email"] = (
            self.expand_to_dict_with_email
        )
        environment.filters["expand_to_str_with_email"] = (
            self.expand_to_str_with_email
        )
        environment.filters["list_in_str"] = self.list_in_str
        environment.filters["wrap_credits"] = self.wrap_credits
        environment.filters["with_project_credit"] = self.with_project_credit
        environment.filters["split_contacts"] = _split_contacts
        environment.filters["validate_contact_pair"] = (
            self.validate_contact_pair
        )
        environment.filters["validate_single_github_username"] = (
            self.validate_single_github_username
        )
        environment.filters["default_security_contact"] = (
            self.default_security_contact
        )
        environment.filters["format_security_contact"] = (
            self.format_security_contact
        )

    def expand_to_dict_with_email(self, contacts):
        """Expand names and emails to a list of dicts."""
        names, emails = _split_contacts(contacts)
        people_contact_info_Extension = ""
        for n, e in zip(names, emails):
            n = json.dumps(n, ensure_ascii=False)
            email_field = (
                f", email={json.dumps(e, ensure_ascii=False)}" if e else ""
            )
            people_contact_info_Extension += f"  {{name={n}{email_field}}},\n"
        people_contact_info_Extension = (
            "[\n" + people_contact_info_Extension + "]"
        )
        return people_contact_info_Extension

    def expand_to_str_with_email(self, contacts):
        """Expand names with emails in parentheses."""
        names, emails = _split_contacts(contacts)
        return self.list_in_str(
            [
                f"{name} ({email})" if email else name
                for name, email in zip(names, emails)
            ]
        )

    def list_in_str(self, items):
        """Convert a list of items to a comma-separated string with
        'and' before the last item."""
        if isinstance(items, str):
            items = [item.strip() for item in items.split(",")]
        if len(items) == 1:
            return items[0]
        if len(items) == 2:
            return " and ".join(items)
        return ", ".join(items[:-1]) + ", and " + items[-1]

    def with_project_credit(self, names, project_name):
        """Add the credit to the contributors of the project to the
        names, unless the names already end with such a credit."""
        if PROJECT_CREDIT.search(names):
            return names
        credit = f"contributors to the {project_name} project"
        return self.list_in_str(f"{names}, {credit}")

    def wrap_credits(self, names, prefix):
        """Wrap file credits between complete names."""
        lines = [prefix]
        for name in re.split(r"(?<=,) +| +(?=and )", names + "."):
            line = f"{lines[-1]} {name}"
            if len(f"# {line}") <= 79:
                lines[-1] = line
            else:
                lines.append(name)
        return "\n# ".join(lines)

    def validate_contact_pair(self, contacts, role):
        """Validate a contact pair during Cookiecutter prompting."""
        try:
            _split_contacts(contacts)
        except KeyError as error:
            raise ClickException(f"{role}: {error.args[0]}") from None
        return ""

    def validate_single_github_username(self, username):
        """Validate a single GitHub login during prompting."""
        if not isinstance(username, str) or not re.fullmatch(
            r"[A-Za-z0-9_-]+", username
        ):
            raise ClickException(
                "authorized_maintainer_github_username: Enter exactly "
                "one GitHub username, without @, spaces, commas, "
                "or semicolons."
            )
        return ""

    def default_security_contact(self, maintainers, authors):
        """Prefer the first maintainer with an email, then an author."""
        for contacts in (maintainers, authors):
            for name, email in zip(*_split_contacts(contacts)):
                if email:
                    return f"{name}, {email}"
        return ""

    def format_security_contact(self, contact):
        """Check the security contact before rendering the policy."""
        if not contact:
            return ""
        try:
            names, emails = _split_contacts(contact)
            if len(names) == 1 and emails[0]:
                return f"{names[0]} <{emails[0]}>"
        except KeyError:
            pass
        raise ClickException(
            "security_contact: Enter one name and email address, "
            "e.g., Jane Smith, security@example.org."
        )
