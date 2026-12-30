=============
Release notes
=============

.. current developments

0.4.1
=====

**Fixed:**

* Call release ``0.3.1`` of ``scikit-package/release-scripts`` in the workflow files of a generated package, of ``scikit-package`` itself and in the documentation. With this release, a news file that the release cannot read fails the pull request that adds it and the pre-release, with a message that names the file and the line, and news items written on several lines stay inside their bullet in ``CHANGELOG.rst``.


0.4.0
=====

**Added:**

* Add the ``-e`` (``--editable``) option to ``package update`` to update a package with a local template, for example to test a pre-release of ``scikit-package`` before it is released.
* Document how to test a pre-release of ``scikit-package`` on an existing package.
* Add ``AGENTS.md`` with the group standards for coding agents, and a ``CLAUDE.md`` that imports it, to Level 5 projects.
* Replace ``AGENTS.md`` with the latest version during ``package update`` and keep the project's ``CLAUDE.md``, adding the ``AGENTS.md`` import if it is missing.
* Added ``-e``/``--editable`` option to ``package create`` to run cookiecutter with a local template, e.g. ``package create -e <path> public``.
* List ``scikit-package`` in ``requirements/tests.txt`` of the generated package, so the ``package`` CLI such as ``package add news`` is available in the package environment without switching to a separate ``skpkg-env`` environment.
* Add FAQ entry and release guide note explaining that a full release tag must be on the latest commit of ``main``, with steps to fix a mis-placed tag.
* Added black configuration load in pyproject.toml for linting workflow
* Add FAQ entry on how to include data files needed at runtime and load them with ``importlib.resources.files``.
* Add step-by-step instructions for adding a new journal template to ``scikit-package-manuscript`` and releasing it so it appears in ``package create manuscript``.
* Support ``package create -e <path> manuscript`` to create a manuscript from a local ``scikit-package-manuscript`` folder, for testing new journal templates.
* Convert saved author and maintainer settings from earlier templates when running ``package update``.
* Added a `pre-commit` test workflow for newly build package

**Changed:**

* Changed ``package update`` to keep the project's ``README.rst``, ``LICENSE.rst``, ``CHANGELOG.rst``, documentation and existing requirements. The command no longer adds new documentation files from the template. It suggests README badge updates and missing test and build dependencies in the terminal. This release still updates ``docs/source/conf.py`` and ``requirements/docs.txt`` from the template.
* Migrated ``.codespell/ignore_words.txt`` and ``.codespell/ignore_lines.txt`` to ``ignore-words.txt`` and ``ignore-lines.txt``. If both names exist, the updated project keeps entries from both files.
* Updated the Black pre-commit hook from ``26.3.1`` to ``26.5.1`` in ``scikit-package`` and its template.
* Long copyright and contributor lists in generated Python files now wrap between names to keep each name on one line.
* Check the settings saved in the ``cookiecutter.json`` of a package against the local template when ``-e`` is used, as is done for a released template.
* Update the ``scikit-package`` citation in the README and documentation to the published Digital Discovery (2026) article, https://doi.org/10.1039/d6dd00121a.
* Ship the GitHub workflow files in the template instead of downloading them from ``scikit-package/release-scripts`` when a package is created or updated.
* Call release ``0.3.0`` of ``scikit-package/release-scripts`` from the generated workflow files instead of the ``v0`` branch.
* Default ``license_holders`` to "Contributors to the <project_name> project" and default ``contributors`` to the author names.
* Append "and contributors to the project" to the contributors list in generated files, and say so in the ``contributors`` prompt.
* Renamed ``maintainer_github_usernames`` to ``authorized_maintainer_github_username`` for the single release-authorized GitHub user. Multiple project maintainers remain supported.
* Update saved ``cookiecutter.json`` files to use the authorized username key. Rename the key in personal defaults as well.
* Document CI Python version selection from requires-python, with explicit workflow overrides and classifier fallback.
* Use ``pathlib.Path`` instead of ``os.path`` when resolving the news file path.
* Enter author and maintainer name/email pairs together and list both roles in AUTHORS.rst.
* Accept contacts with optional emails and optional email angle brackets.
* Use project-specific contributor and license-holder defaults and a single release-authorized GitHub username.
* Support Python 3.13, 3.14 and 3.15, and no longer Python 3.12, in ``scikit-package`` and by default in new packages.
* Show the current default Python versions in the prompts of ``package update`` instead of the versions saved in the ``cookiecutter.json`` of the package, so that packages move to the current versions when they are updated.
* Rewrote the ``package update conda-forge`` documentation to explain what the command automates and what it deliberately leaves to the user, the one-time fork/clone/remote setup it expects, the git operations it performs, its rollback behaviour, and a troubleshooting table of its error messages.
* Use ``pathlib.Path`` instead of ``os.path`` for path handling in the conda-forge update command.
* Renamed the internal ``cf`` module to ``conda_forge`` for readability. No change to the ``package update conda-forge`` CLI.
* Launch ``cookiecutter`` as ``python -m cookiecutter`` in ``package create`` so it no longer depends on a ``cookiecutter`` executable or ``.bat`` shim being on the Windows ``PATH``.
* Read and write text files with an explicit ``utf-8`` encoding instead of the platform default, which is ``cp1252`` on Windows and failed on non-ASCII content such as author names.
* Run the news check for ``scikit-package`` itself on ``pull_request`` with read-only permissions instead of ``pull_request_target``, matching the template.
* Require ``setuptools>=77.0`` in ``[build-system]`` for both ``scikit-package`` and the generated package, since SPDX license expressions need PEP 639 support.
* Changed the order of cookiecutter template question, with project name comes first
* Use ``Name, email`` or ``Name`` for contacts in ``cookiecutter.json``, separating people with semicolons.
* The ``matrix-and-codecov.yml`` workflow of a generated package now calls ``_matrix-and-codecov.yml``, the new name of the matrix workflow in release ``0.3.0`` of ``scikit-package/release-scripts``. The old name, ``_matrix-and-codecov-on-merge-to-main.yml``, still works, so packages do not have to change, and they receive the new name when they run ``package update``.
* The workflows that ``scikit-package`` runs on itself and the workflow snippets in the documentation now call release ``0.3.0`` of ``scikit-package/release-scripts`` instead of the ``v0`` branch.
* Give each case in Pytest example 1 of the Billinge group standards its own ``C1:``-style comment.
* Changed codespell files linking from underscore to hyphon linking

**Fixed:**

* Projects without the template app no longer get its console script during ``package update``.
* Fix the broken CI badge in the project and Level 5 template READMEs and stale documentation references by using the renamed ``matrix-and-codecov.yml`` workflow filename.
* Fix ``package create public`` and ``package update`` silently producing a package without GitHub workflow files when the download from GitHub failed.
* Generate the correct requires-python upper bound for Python 3.9.
* remove branch qualifier from git check-news-item.yml workflow file
* Fix a malformed hyperlink target in the manuscript documentation that raised a warning on every documentation build.
* Add ``pip`` to the documented ``conda create`` command. Python 3.14 environments do not include it by default, so the following ``pip install`` step failed with "command not found".
* Local development installs now use ``pip install -e . --no-deps --no-build-isolation`` with the build backend installed from conda-forge, so no package is downloaded from PyPI. Previously pip fetched ``setuptools`` and ``setuptools-git-versioning`` from PyPI through build isolation despite ``--no-deps``.
* Fixed api-doc autobuild with distribution name
* Updated text for creating an env in the README to use a hyphen rather than an underscore which is no longer group standard.
* FAQ instructions for testing local changes to the code and the template, which no longer worked.
* The matrix workflows of a generated package no longer print the ``set-output`` deprecation warning, because the workflow files now call a release of ``scikit-package/release-scripts`` that has the fix.
* Correct the Level 3 PowerShell command for ``PYTHONPATH`` and show the Conda command for Levels 4 and 5 on one line for Windows users.
* Fix ``package create`` and ``package update`` stopping with an error when the cached template was from an older release. The outdated cached template is now removed, so that the requested release is downloaded. A cached template that holds local changes is kept, and the message says what to do.
* Fix the documented SPEC 0 support window for Python versions, which is 36 months and not 72 months.
* Fix ``package update`` adding a second ``and contributors to the ... project`` to the contributors when the credit saved in ``cookiecutter.json`` was written differently from the project name, for example with a capital letter. A saved credit is now kept as it was written, and the standard credit is only added to contributors that have none.
* Skip feedstocks that cannot be resolved on PyPI instead of aborting the whole listing, and list feedstocks in a stable sorted order.
* Check that the GitHub CLI is installed before any changes are made, instead of failing after the branch has already been pushed.
* Restore the feedstock clone to its original branch when any step of ``package update conda-forge`` fails, rather than leaving a half-finished branch behind.
* Only rewrite the ``sha256`` of the top-level ``source`` section of ``meta.yaml``. Recipes with several sources, or with the hash held in a Jinja variable, are no longer corrupted.
* Verify that the ``upstream`` remote points at the expected feedstock rather than only checking that a remote of that name exists.
* Look up the default branch of the upstream feedstock instead of assuming ``main``, so feedstocks on ``master`` or any other default branch work.
* No longer discard uncommitted work in the feedstock clone. ``package update conda-forge`` used to run ``git stash`` without ever restoring it; it now refuses to run on a dirty clone and tells you to commit or stash first.
* Quote the pull request title in ``package update conda-forge`` with double quotes. Single quotes are not quote characters in the Windows ``cmd.exe`` shell, so ``gh pr create`` received a split title and failed.
* Declare the license as the SPDX expression ``BSD-3-Clause`` with ``license-files`` in ``pyproject.toml``.
* Set the ``target-version`` of ``black`` to the minimum supported Python version in the ``pyproject.toml`` of the template and of ``scikit-package``. ``black`` no longer warns that it cannot parse code formatted for the newest supported Python version when ``pre-commit`` runs on an older one.
* Expand ``~`` and environment variables in the ``feedstock_path`` value of ``~/.skpkgrc``, so that a value such as ``~/dev/feedstocks`` is found instead of reported as a missing directory.
* Fixed CLI entry point generated with correct module path in `project.scripts`

**Removed:**

* ``diffpy.utils`` is no longer a dependency of ``scikit-package``. ``package add deprecation`` now builds its docstring without it and prints the same text as before.
* FAQ entry on ``pull_request`` vs ``pull_request_target``, since the news check workflow now uses ``pull_request`` with read-only permissions.
* Remove the deprecated ``License :: OSI Approved :: BSD License`` classifier from ``pyproject.toml``.

**Security:**

* Add ``SECURITY.md`` to ``scikit-package`` and generated Level 5 projects.


0.3.1
=====

**Changed:**

* Use PyCQA/docformatter to format python docstring.
* Updated pre-commit hook versions in pre-commit-config file.

**Fixed**:

* Fixed running single docs-on-dispatch workflow on Github Action
* Fix post_gen hook: fall back to template default for unknown workflow_input keys



0.3.0
=====

**Added:**

* Enable configuring Python versions either in pyproject.toml or GitHub workflow .yml files.
* Support Python 3.14.
* Add ``package add deprecation`` to print deprecation docstrings.
* Add documentation for how to deprecate functions.
* Added documentation for a local installation with the package update and package create commands.
* Add package broadcast <issue-url> to broadcast a issue to multiple GitHub repositories.
* Run package update on scikit-package.
* Added step in release checklist to run manually dispatch matrix tests.
* Support setting multiple authors and maintainers.

**Changed:**

* Add `.placeholder` for `img` and `snippets` to replace example files when user run `package update`
* Changed ``package add news`` by removing ``-m`` flag. User now specifies message directly after specified flag with no ``-m`` necessary.

**Fixed:**

* use ``news`` from the repo in the tests since ``news`` is added in the source list.
* update m2r dependence to m2r2 everywhere
* Get the correct scikit-package version

**Removed:**

* Remove Python 3.11.


0.2.1
=====

**Fixed:**

* Remove the directory ``news/`` dependency to pass the tests.
* handle package names containing dashes during ``package update``.


0.2.0
=====

**Added:**

* Let ``package create <subcommand> -h`` display help text.
* Add the ``package update`` command to update existing ``sckit-package`` standard packages.
* Include package build api-doc instruction for namespace import.
* Use the latest release tag for all entry points of running cookiecutter.
* Add ``app.py`` file for basic CLI and add ``--version`` command for ``scikit-package``.
* Add tutorial for ``scikit-package-manuscript``.
* Add an instruction how to run extra custom CLI commands in test-on-pr and matrix CI.
* Add instructions for creating a news item by running ``package add news --<news-type> -m "<message>"`` in the documentation.
* Add ``docformatter`` configuration in ``pyproject.toml``.
* Add unit tests for updating meta.yaml for package update conda-forge and news item for package add news.
* Implement ``package add news -a -m "<message>"`` and ``package add no news -m "<message>"`` to streamline news item creation process
* Implement ``package build api-doc`` CLI to generate API .rst files for namespace support packages.
* Check the package is available on PyPI right after running package create conda-forge.
* Allow user to reuse the input in the prompts through project-level config file.
* Include introductory code snippets under the Getting Started page for first-time users.
* Correct typos and mistakes in migration portion of documentation.
* Implement ``package update feedstock`` to streamline making a conda-forge feedstock version update PR after PyPI release.
* Add instruction on how to use package update conda-forge in the conda-forge release guide
* Add tutorial in docs for how to call workflow files that don't upload to Codecov.
* Provide a better help description for ``package add news`` command.

**Fixed:**

* Fix ``pre-commit`` errors in PR template, init file generator, and ``test_functions.py``
* Use plural names from /doc to /docs and requirements/test.txt to requirements/tests.txt.
* Use simpler assertions in ``test_copy_all_files_bad``.

**Removed:**

* Remove ``$`` from codeblock in documentation.


0.1.0
=====

**Added:**

* Describe the difference between public and private functions in level 2 of the documentation.
* Provide instructions on how to ensure CHANGELOG.rst can be modified during release by bypassing rulesets if there are any.
* Provide an instruction when not to follow the file/folder naming convention for configuration files.
* Include a demo GIF file in the Sphinx documentation.
* Add note to instruct users to keep functions as modular as possible.
* Add 5 entry points (Lv1-3, Lv4, Lv5, Lv4-5, legacy to Lv5) in the tutorials section and the overview page.
* Add entry point of ``package create manuscript`` to create a manuscript template.
* Add ``package create conda-forge`` command to create a conda-forge recipe meta.yml file.
* Add instruction when to use hyphens or underscores for file and folder names under FAQ.
* Start implementing guilabel in Sphinx for clickable items in tutorials.
* Add tutorial for migrating Level 4 to Level 5 of sharing code.
* Add reasons we have adopted README.rst in Level 5 under FAQ section.
* Add Billinge group coding standards and workflows as a standalone section in the official ``scikit-package`` documentation.
* Add PR template to save maintainer's time and to help contributors generate and update public facing documentations.
* Add .readthedocs.yaml under the template folder to allow preview documentation on each PR.
* Add instructions on how to use alias shortcut for creating news file in Level 5.
* Implement package create workspace, package create system, and package create public CLI commands.
* Add descriptions on conda-forge, conda, and installers like miniconda, miniforge in the FAQ section.
* Include an example section in the official documentation.
* Allow preview rendered documentation in each pull request.
* Provide a starting template for Sphinx on how to reuse .rst file, attach images, and write code snippets in the documentation.
* Add a figure on pre-commit local and remote setup across Level 3 to 5 under FAQ.
* Support for copying code-blocks in documentation using sphinx_copybutton extension.
* Define clear roles for the owner and maintainer. The maintainer has merge and release rights, while the owner oversees the project, similar to a Principal Investigator (PI) in a research group.
* Add an example piece of code under the src directory to show how to develop new lines of code.
* Add section dividers in the nav of the ``scikit-package`` documentation into getting started, tutorials, release guides, programming guides, examples, support, and reference.
* Add a guide to use ``.rst`` backquotes for writing news items.
* Add instructions on how to render API ``.rst`` files without forking for standard and include a keyboard shortcut for using auto_api.py to generate API ``.rst`` files for package with namespace.
* Add descriptions for each workflow in Level 5 in a PR.
* Add an explicit instruction to configure conda-forge channel in Level 4, 5 tutorial instructions.
* Add instruction on how to avoid pre-commit auto-fix stash problem in the FAQ section.
* Add instruction on how to migrate ``.md`` to ``.rst`` file using a tool during Level 4 to 5 migration.
* Indicate the correction software version will be available in documentation built by readthedoc in each PR.
* Add "Edit on GitHub" link for each page in the documentation.
* Add docstrings to the dot_product function used for the demo code.
* Add how to solve CI error encountered with news GitHub CI under FAQ.
* Add logo to documentation header.
* Add instructions to use ``vulture`` in Level 5 and before PyPI release.
* Add a FAQ section on which workflow files to update when there is a new stable Python version.
* Add ``$`` for shell script commands in the documentation.
* Add instrunctions on how to setup write permission in GitHub workflows at the org and repository level.
* Add instructions on how to set logo and favicon in the documentation.
* Add step-by-step guides for Level 1 through Level 4 of sharing code.
* allow user to set default configs from `.skpkgrc`.
* allow user to change configs path by system variable `SKPKG_CONFIG_FILE`
* Add ``_build`` to ``.gitignore`` to prevent accidental commit of docs when using ``sphinx-reload``.

**Changed:**

* Instruct user to install API .rst file generation package from conda-forge instead of PyPI.
* Update QR code linking to the scikit-package documentation after migrating from Billingegroup.
* Provide step-by-step command-line instructions for Level 1 through 3 tutorials with recommended setup using Git for Windows and bash configuration.
* Modify Development Status from 5 to 3 in ``pyproject.toml``.
* Adopt Semantic Versioning 2.0.0 for pre-release GitHub tag name.
* Change cookiecuter user input value from ``github_org`` to ``github_username_or_orgname``.
* Transfer repository from billingegroup org to ``scikit-package`` org.
* Change ``github_admin_username`` to ``maintainer_github_username`` in release workflow to be compatible with skpkg.
* Change ``proj_owner`` to ``maintainer`` in Level 5 user inputs in cookiecutter to reflect that any developer including the project owner can help with package maintenance.

**Fixed:**

* Add ``make`` to ``requirements/docs.txt``.
* Refactor ``package create`` subcommands to easily add more commands under ``app.py``.
* Use the latest user prompts from ``package create conda-forge`` for ``meta.yml`` creation.
* Lowercase package directory name under src directory for namespace package.
* Update ``GITHUB_ADMIN_USERNAME`` to ``MAINTAINER_GITHUB_USERNAME`` in ``post_gen_hook.py`` to dynamically generate GitHub workflow files.
* Fixed the problem of a directory folder not being initialized with underscore.
* Remove the import of extend_path from pkgutil in ``diffpy/__init__.py`` in ``post_gen_hook.py`` when creating a new project with with the project name of ``<org-name>.<project-name>``.
* Remove ``requirements/README.txt`` containing instructions for listing dependencies for the package. The instruction is already provided in the official documentation.

**Removed:**

* Prevent running additional tests-on-PR CI when a PR is merged.
* Remove hard-coded ``diffpy`` in README.
* Remove environment.yml in the cookiecutter and skpkg repos since the centralized scripts no longer require it as the conda-forge channel is set in those scripts by default.


0.0.3
=====

**Added:**

* Added new logo
* Add a one-liner in README and index that the package is built and maintained using ``scikit-package``.
* Add logo for Github social preview.


0.0.2
=====

**Changed:**

* Provide separate documentation instructions for starting a new project vs. migrating an existing package.


0.0.1
=====

**Added:**

* Add full description of ``scikit-package`` in ``pyproject.toml``.
* Add motivating statements under the Statement of need section in ``index.rst``.
* Add ``package create`` and ``package update`` commands once ``scikit-package`` is installed.
* Add instructions on pre-commit GitHub setup, how to test package and render doc locally
* Add FAQ descriptions on Github workflow, namespace package setup, deploy docs via GitHub Actions
* Add extra metadata of email, name, username, license holder, etc. collected to dynamically populate rendered cookiecuttered files.
* Add conda-forge feedstock creation and maintenance guide.
* Add instructions for Codecov setup in documentation.
* Add FAQ section to the documentation on how to customize the template and design decisions for the current setup.
* Add demo .gif file used in README.rst in generating a package and building documentation with ``scikit-package``.
* Add ``Getting started`` page in documentation.
* Add FAQ section on why both ``pip.txt```` and ``conda.txt`` added.
* Add FAQ section on how version is set and retrieved dynamically.
* Support Billinge group's reusesable workflow by adding requirement files and ``environment.yml``.
* Add Sphinx documentation for ``scikit-package``.
* Add documentation for Python package release with GitHub Actions.
* Use field-list feature in Sphinx to better manage the user inputs in How to cookiecut package section
* Add automatic linting of .md, .yml, .rst files via prettier hook in ``pre-commit``.
* Add automatic docstring linting with PEP 257 compliance with ``docformatter`` in ``pre-commit``.
* Configure ``PYTHON_MAX_VERSION`` and ``PYTHON_MIN_VERSION`` in ``docs/source/conf.py`` to increase maintainability throughout the documentation.

**Changed:**

* Rename repositroy and package name to ``scikit-package``.
* Import ``package_dir_name```` in the ``__init__.py`` instead of ``conda_pypi_package_dist_name`` to ensure package import is lowercased.
* Change default line-length to 79 characters in ``black``, ``flake``, and ``isort`` configuration files for PEP8 compatibility.
* Change question and default answer format on user prompt on C extension and headless GUI with improved wording.
* Standarlize the current repository based on ``scikit-package`` structure.

**Fixed:**

* Update corresponding email to sbillinge@ucsb.edu.
