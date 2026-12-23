import shutil
import tomllib
from pathlib import Path

from scikit_package.utils import auth, io

NEWS_HEADER_MAP = {
    "add": "**Added:**",
    "change": "**Changed:**",
    "deprecate": "**Deprecated:**",
    "remove": "**Removed:**",
    "fix": "**Fixed:**",
    "security": "**Security:**",
}

TEMPLATE_PATH = "news/TEMPLATE.rst"
NEWS_DIR = "news"
BLACK_CONFIG = r"""[tool.black]
line-length = 79
include = '\.pyi?$'
exclude = '''
/(
    \.git
  | \.hg
  | \.mypy_cache
  | \.tox
  | \.venv
  | \.rst
  | \.txt
  | _build
  | buck-out
  | build
  | dist

  # The following are specific to Black, you probably don't want those.
  | blib2to3
  | tests/data
)/
'''
"""


def _check_news_file_exists(branch_name):
    """Ensure <branch-name>.rst file exists, otherwise create it."""
    path = Path(NEWS_DIR) / f"{branch_name}.rst"
    if not path.exists():
        shutil.copy(TEMPLATE_PATH, path)
    return path


def _insert_news_item(lines, flags, message):
    new_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        new_lines.append(line)
        for flag in flags:
            if stripped == NEWS_HEADER_MAP[flag]:
                j = i + 1
                while j < len(lines) and lines[j].strip() in (
                    "",
                    "* <news item>",
                ):
                    j += 1
                new_lines.append("\n")
                new_lines.append(f"* {message}\n")
                if j >= len(lines) or lines[j].strip().startswith("**"):
                    new_lines.append("\n")
                i = j - 1
        i += 1
    return new_lines


def _insert_no_news_item(lines, message):
    replaced = False
    new_lines = []

    for line in lines:
        if not replaced and line.strip() == "* <news item>":
            new_lines.append(f"* No news added: {message}\n")
            replaced = True
        else:
            new_lines.append(line)
    return new_lines


def news_item(args):
    """Handle adding a news item or no news item."""
    flags_used = [flag for flag in NEWS_HEADER_MAP if getattr(args, flag)]
    if flags_used:
        flag = flags_used[0]
        message = " ".join(getattr(args, flag))
    else:
        message = " ".join(args.no_news)
    branch = auth.get_current_branch()
    path = _check_news_file_exists(branch)
    lines = io.read_file(path)
    if not flags_used:
        updated = _insert_no_news_item(lines, message)
    else:
        updated = _insert_news_item(lines, flags_used, message)
    io.write_file(path, updated)
    print(f"Done! Appended news item to {path}")


def print_deprecation_docstring(args):
    """Generate a standardized docstring for deprecated functions."""
    if args.new_base is None:
        function_location = args.new_name
    else:
        function_location = f"{args.new_base}.{args.new_name}"
    print(
        "This function has been deprecated and will be removed in version "
        f"{args.removal_version}.\n"
        f"Please use {function_location} instead."
    )


def black_config(args):
    """Add the standard Black configuration to pyproject.toml."""
    path = Path("pyproject.toml")

    try:
        original = path.read_bytes().decode("utf-8") if path.exists() else ""
        config = tomllib.loads(original)
        tool = config.get("tool", {})

        if not isinstance(tool, dict):
            raise ValueError("'tool' must be a TOML table.")
        # Case 1: if we have black configuration before in pyproject.toml,
        # it leaves toml unchanged but proposes the latest scikit-package
        # black configuration for users.
        if "black" in tool:
            print("Black is already configured; pyproject.toml unchanged.")
            print("Proposed scikit-package configuration:")
            print(BLACK_CONFIG)
            return
        # Case 2: if we don't have black configuration in pyproject.toml,
        # or we don't have it, add the latest black configuration.
        updated = original + ("\n\n" if original else "") + BLACK_CONFIG
        tomllib.loads(updated)
        path.write_bytes(updated.encode("utf-8"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"Cannot add Black configuration: {error}") from error

    print("Added Black configuration to pyproject.toml.")
    print("Run 'black .' when ready.")
