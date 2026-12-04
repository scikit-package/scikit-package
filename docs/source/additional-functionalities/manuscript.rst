.. _package_create_manuscript:

Create a configured LaTeX manuscript folder with ``scikit-package``
===================================================================

Overview
--------

This is a tutorial for using ``scikit-package`` to create a configured manuscript folder by running the command

   .. code-block:: bash

	package create manuscript

We strongly recommend that you read through :ref:`manuscript-customize-latex-repo` to unleash the full potential of creating a manuscript folder with ``scikit-package``.

Prerequisites
^^^^^^^^^^^^^^

To proceed with the following steps, we assume that you

#. know how to use ``conda`` to create an environment and install ``scikit-package`` in the environment. Please see :ref:`conda-env-setup-simple` for more information.
#. (Optional) know how to manage repositories on GitHub. Please see the GitHub tutorial `GitHub Hello World <https://docs.github.com/en/get-started/start-your-journey/hello-world>`_ for more information.

.. _manuscript-run-the-command:

Create a manuscript folder with minimum setup.
---------------------------------------------------------------
#. Create a ``conda`` environment with ``scikit-package`` installed and activate the environment. Please see :ref:`conda-env-setup-simple` for more information.

   .. code-block:: bash

	conda create -n <project-name>-env scikit-package
	conda activate <project-name>-env

#. Go to the path where the manuscript folder will be created.

   .. code-block:: bash

	cd <manuscript-folder-parent-folder>

#. Run the command.

   .. code-block:: bash

	package create manuscript

2. Answer the following questions:

    .. include:: ../snippets/user-input-manuscript.rst

    .. note::

        You may press the "Enter" key to accept the default values for the questions.

3. Done! A manuscript folder named ``<project_name>`` is created inside ``<manuscript-folder-parent-folder>``.

.. _manuscript-customize-latex-repo:

(Recommended) Customize the your LaTeX repositories
---------------------------------------------------

The flexibility of using ``package create manuscript`` to create a manuscript folder is the ability to customize LaTeX repositories for different manuscripts. The following steps will help you create a LaTeX repository to be used by ``package create manuscript``.

Example
^^^^^^^

#. Create a GitHub repository. Please see :ref:`create-new-github-repo` for more information. As an example, set ``Repository name`` to be ``my-latex-repo-example``, choose the visibility to be ``public``, and select ``None`` for ``.gitignore`` and ``license``. You will be directed to the ``my-latex-repo-example`` page in GitHub after it is created.

#. Find the ``Quick setup`` section in the ``my-latex-repo-example`` page, choose the ``HTTPS`` option and copy the URL in the section. The URL will be referred to as ``<copied-my-latex-repo-example-url>`` in the following steps.

#. Open the terminal and clone the ``my-latex-repo-example`` repository. After the command, a ``my-latex-repo-example`` folder will be created locally.

   .. code-block:: bash

        cd ~
	git clone <copied-my-latex-repo-example-url>

#. Create ``usepackages.txt`` and ``newcommands.txt`` inside the ``~/my-latex-repo-example`` directory.

    ``usepackages.txt`` is used to import packages using ``\usepackage{graphicx}`` into the main LaTeX file. ``newcommands.txt`` is used to add commands like ``\newcommand{\a_command}[1]{\mathrm{#1}}`` into the main LaTeX file. The main LaTeX file is ``manuscript.tex`` in the manuscript folder by default.

   .. note::
      No LaTeX syntax check is executed during ``package create manuscript``. The content in ``usepackages.txt`` will be inserted after ``\documentclass`` and the content in ``newcommands.txt`` will be inserted after all ``\usepackage`` commands.

   Example of ``usepackages.txt``

   .. code-block:: text

	\usepackage{mathtools}
	\usepackage{amsmath}
	\usepackage{mathtools}
	...

   Example of ``newcommands.txt``

   .. code-block:: text

	\newcommand{\command_1}[1]{\mathrm{#1}}
	\newcommand{\command_2}[1]{\mathbb{#1}}
	\newcommand{\command_3}[1]{\mathcal{#1}}
	...


#. You can also add any additional files inside the ``~/my-latex-repo-example`` folder. These are the files that will be copied directly into the manuscript folder. e.g.

   .. code-block:: bash

	cd ~/my-latex-repo-example
	touch my-class-file.cls
	touch my-style-file.sty
	touch my-bib-file.bib


#. Commit the change and sync the ``my-latex-repo-example`` repository in GitHub.

   .. code-block:: bash

	git add .
	git commit -m 'skpkg: initialize a LaTeX repository'
	git push origin main

#. Done! To test it, go to the path where a manuscript folder will be created and run ``package create manuscript`` with ``<copied-my-latex-example-url>`` as the input for ``<user_latex_repo_url>``.

   .. code-block:: bash

	mkdir ~/my-manuscripts
	cd ~/my-manuscripts
	package create manuscript

A manuscript folder will be created in the ``~/my-manuscripts``. Files from the ``my-latex-repo-example`` GitHub repo will be copied into the manuscript folder. Packages and commands in ``usepackages.txt`` and ``newcommands.txt`` will be inserted after ``\documentclass`` in the main LaTeX file (``manuscript.tex`` by default) in the manuscript folder. The names of all ``.bib``  will be added to the ``\bibliography`` entry in the main LaTeX file.

In this example, we used a GitHub repository named ``my-latex-repo-example`` to store the LaTeX files. The repository is maintained locally in ``~/my-latex-repo-example`` and five files ``my-class-file.cls``, ``my-style-file.sty``, ``my-bib-file.bib``, ``usepackages.txt`` and ``newcommands.txt`` are created inside ``my-latex-repo-example``. The name for the repository and its local location can be chosen freely. You can also add, remove, or modify any files in that repository.

.. _manuscript-add-journal-template:

Want a new manuscript template?
----------------------------------------------------------------------

Feel free to contribute it! Journal templates live in the `scikit-package-manuscript <https://github.com/scikit-package/scikit-package-manuscript>`_ repository. If you are not familiar with GitHub, please open an issue there and attach the journal's LaTeX files, and we will add the template for you. Otherwise, follow the steps below.

How journal templates work
^^^^^^^^^^^^^^^^^^^^^^^^^^

Each journal template is a folder under ``templates/`` in ``scikit-package-manuscript``, e.g. ``templates/article``, ``templates/iucr`` and ``templates/revtex``. When you run ``package create manuscript`` and choose a ``journal_template``, every file in that folder is copied into your new manuscript folder. Then the files from your ``user_latex_repo_url`` repository are copied in, and ``manuscript.tex`` is edited as follows:

- All ``\usepackage`` lines, together with the contents of ``usepackages.txt`` and ``newcommands.txt``, are placed directly below the ``\documentclass`` line.
- Any ``\bibliography{...}`` line is replaced by a single ``\bibliography{...}`` line that lists every ``.bib`` file in the manuscript folder, placed directly above ``\end{document}``. Lines such as ``\bibliographystyle{...}`` are kept.

Add a new journal template
^^^^^^^^^^^^^^^^^^^^^^^^^^

#. Fork and clone `scikit-package-manuscript <https://github.com/scikit-package/scikit-package-manuscript>`_, then create a new branch from ``main``, e.g. ``git checkout -b <journal-name>``.

#. Create a folder ``templates/<journal-name>``. Use a short lowercase name with hyphens, e.g. ``phil-trans-a``. This name is what users will see in the ``journal_template`` prompt.

#. Copy the journal's LaTeX files (``.cls``, ``.sty``, ``.bst``, logos, etc.) into ``templates/<journal-name>``.

#. Add the main LaTeX file and name it ``manuscript.tex``. If the journal calls its example file something else, e.g. ``template.tex``, rename it. ``manuscript.tex`` must contain a ``\documentclass`` line and an ``\end{document}`` line. Put a ``\bibliography{...}`` line and the journal's ``\bibliographystyle{...}`` line where the reference list should appear. We recommend copying ``rebuttal.tex`` and ``supplementary-information.tex`` from ``templates/article`` as well, so that every template provides the same set of files.

#. Remove files that should not be in every new manuscript, such as LaTeX build files (``.aux``, ``.log``, ``.out``, ``.bbl``) and the compiled PDF of the example. Avoid generic file names like ``newcommands.txt`` or ``usepackages.txt``, because a file with the same name in a user's LaTeX repository makes ``package create manuscript`` stop with a ``FileExistsError``.

#. Add the template name to the ``journal_template`` list in ``cookiecutter.json`` at the top level of the repository. The first entry in the list is the default.

   .. code-block:: json

      "journal_template": ["article", "iucr", "revtex", "phil-trans-a", "<journal-name>"],

#. Add a news item under ``news/``, e.g. ``* Add <journal name> template.`` under ``**Added:**``. See :ref:`news-item-practice` for more information.

#. Test the template before making a PR. Push your branch to your fork, then run ``cookiecutter`` on that branch from an empty folder.

   .. code-block:: bash

      git push origin <journal-name>
      mkdir ~/test-manuscripts
      cd ~/test-manuscripts
      cookiecutter https://github.com/<your-username>/scikit-package-manuscript --checkout <journal-name>

   Choose ``<journal-name>`` for ``journal_template``. If ``cookiecutter`` asks whether to delete and re-download the existing copy of the template, answer ``yes``. Then compile ``manuscript.tex`` in the new folder, e.g. with ``pdflatex`` and ``bibtex``, or by uploading the folder to Overleaf, and check the PDF.

   .. note::

      Running ``package create manuscript`` will not show your new template yet. It always uses the latest release of ``scikit-package-manuscript`` (see below). Running ``cookiecutter`` on a local folder does not work either, because the template files are read from the copy of the repository that ``cookiecutter`` downloads into ``~/.cookiecutters/scikit-package-manuscript``.

#. Create a PR to the ``main`` branch of ``scikit-package-manuscript``.

Make the new template available in ``package create manuscript``
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

``package create manuscript`` uses the latest GitHub release of ``scikit-package-manuscript``, not its ``main`` branch. A merged template therefore appears only after a maintainer makes a new release:

#. Merge the PR, then run ``git checkout main && git pull upstream main``.

#. Tag the latest commit on ``main`` with the next version and push the tag, e.g.

   .. code-block:: bash

      git tag 0.3.2
      git push upstream 0.3.2

   The tag must be on the latest commit of ``main``. The release workflow updates ``CHANGELOG.rst`` from the news items and creates the GitHub release. See :ref:`release-pypi-github` for more information. ``scikit-package-manuscript`` is released on GitHub only, not on PyPI.

#. Once the release appears at https://github.com/scikit-package/scikit-package-manuscript/releases, run ``package create manuscript`` and confirm that ``<journal-name>`` is offered in the ``journal_template`` prompt.
