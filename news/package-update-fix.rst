**Added:**

* <news item>

**Changed:**

* Changed ``package update`` to keep the project's ``README.rst``,
  ``LICENSE.rst``, ``CHANGELOG.rst``, documentation and existing requirements.
  The command suggests badge and dependency changes in the terminal.
  This release still updates ``docs/source/conf.py`` and
  ``requirements/docs.txt`` from the template.
* Migrated ``.codespell/ignore_words.txt`` and ``.codespell/ignore_lines.txt``
  to ``ignore-words.txt`` and ``ignore-lines.txt``. If both names exist,
  the updated project keeps entries from both files.

**Deprecated:**

* <news item>

**Removed:**

* <news item>

**Fixed:**

* Fixed the template app's entry point during ``package update``.
  Projects without the template app no longer get its console script.

**Security:**

* <news item>
