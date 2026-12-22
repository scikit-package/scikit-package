**Added:**

* <news item>

**Changed:**

* Changed ``package update`` to keep the project's ``README.rst``,
  ``LICENSE.rst``, ``CHANGELOG.rst``, documentation and existing requirements.
  The command no longer adds new documentation files from the template.
  It suggests README badge updates and missing test and build dependencies
  in the terminal.
  This release still updates ``docs/source/conf.py`` and
  ``requirements/docs.txt`` from the template.
* Migrated ``.codespell/ignore_words.txt`` and ``.codespell/ignore_lines.txt``
  to ``ignore-words.txt`` and ``ignore-lines.txt``. If both names exist,
  the updated project keeps entries from both files.
* Updated the Black pre-commit hook from ``26.3.1`` to ``26.5.1`` in
  ``scikit-package`` and its template.
* Long copyright and contributor lists in generated Python files now wrap
  between names to keep each name on one line.

**Deprecated:**

* <news item>

**Removed:**

* <news item>

**Fixed:**

* Projects without the template app no longer get its console script during
  ``package update``.

**Security:**

* <news item>
