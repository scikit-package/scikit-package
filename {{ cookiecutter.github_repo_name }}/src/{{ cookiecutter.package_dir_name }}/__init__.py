#!/usr/bin/env python
##############################################################################
# {%- set nb='\xa0' %}{% set text|replace('# ', '')|replace(','~nb, ', ') -%}
# (c) {% now 'utc', '%Y' %} {{ cookiecutter.license_holders|replace(' ',nb) }}.
# All rights reserved.
#
# File coded by: {{ cookiecutter.__contributors_str | replace(' ', nb) }}.
# {%- endset %}{% set text = text | replace(nb ~ 'and' ~ nb, ' and' ~ nb) %}
# {{ text|wordwrap(77,false,'\n# ',false)|replace(nb,' ')|replace('# #','#') }}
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
