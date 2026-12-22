#!/usr/bin/env python
##############################################################################
# {%- set copyright %}(c) {% now 'utc', '%Y' %}{% endset %}
# {{ cookiecutter.license_holders | wrap_credits(copyright) }}
# All rights reserved.
#
# {{ cookiecutter.__contributors_str | wrap_credits("File coded by:") }}
#
# See GitHub contributions for a more detailed list of contributors.
# https://github.com/{{ cookiecutter.github_username_or_orgname }}/{{ cookiecutter.github_repo_name }}/graphs/contributors
#
# See LICENSE.rst for license information.
#
##############################################################################
"""{{ cookiecutter.project_short_description }}"""

# package version
from {{cookiecutter.package_dir_name}}.version import __version__  # noqa

# silence the pyflakes syntax checker
assert __version__ or True

# End of file
