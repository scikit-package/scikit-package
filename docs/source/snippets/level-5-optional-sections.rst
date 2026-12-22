Preview documentation in each pull request
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Do you want to review documentation changes easily? Follow the instructions in :ref:`faq-doc-pr-preview` to view rendered documentation for each pull request with a public URL.

Build API reference documentation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. include:: ../snippets/api-reference-doc.rst

Set up default prompt values
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

When you create a new project in Level 5, you will be prompted to enter the values for some variables, like ``authors``, ``maintainers`` and ``authorized_maintainer_github_username``. These variables have default values in the package. It can save your time and reduce errors if you can change the default values that are more relevant for your installation of ``scikit-package``.

To set up your own default promprt values, please refer to :ref:`faq-set-default-prompt-value`.

Update your level-5 packages without manual file migration
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Tired of manually migrating files when updating your level-5 packages to the newest ``scikit-package`` standard? Try the ``package update`` command! It works like ``package create public``, but it automatically migrates your existing package files and removes placeholder files in the template.

The updated package keeps your ``README.rst``, ``LICENSE.rst``, ``CHANGELOG.rst``, ``tests/conftest.py``, documentation and existing requirements files. It adds missing requirements files from the template and leaves out new documentation files.

The template supplies ``pyproject.toml`` and the GitHub workflows. In this release, it also replaces ``docs/source/conf.py`` and ``requirements/docs.txt``. If either file changes, run the ``git diff`` command printed in the terminal to review the changes and restore any settings you need.

The terminal also shows suggested updates to your README badges and lists packages you may want to add to ``requirements/tests.txt`` or ``requirements/build.txt``.

``package update`` uses the template of the latest full release. To try the template of a pre-release or of a local copy of ``scikit-package``, see :ref:`faq-test-pre-release`.
