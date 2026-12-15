# Working on {{ cookiecutter.project_name }}

The distribution is `{{ cookiecutter.conda_pypi_package_dist_name }}`. Import it as
`{{ cookiecutter.package_dir_name }}`. Its source is in `src/{{ cookiecutter.package_dir_name | replace('.', '/') }}/`.

## Development environment

Work from the repository root. Reuse an existing environment that meets
`requires-python` in `pyproject.toml`. To set up a new one, run

```sh
conda create -n {{ cookiecutter.conda_pypi_package_dist_name }}-env -c conda-forge python={{ cookiecutter.maximum_supported_python_version }} pip setuptools setuptools-git-versioning pre-commit --file requirements/conda.txt --file requirements/tests.txt{% if cookiecutter.project_needs_c_code_compiled == "Yes" %} --file requirements/build.txt{% endif %}
conda activate {{ cookiecutter.conda_pypi_package_dist_name }}-env
python -m pip install -e . --no-deps --no-build-isolation
```

## Making changes

- Keep each change focused on one issue. Preserve unrelated edits and
  existing public APIs unless the task calls for a change.
- Follow the project's Black, isort and Flake8 settings. Use NumPy-style
  docstrings for public functions and update `docs/source/` when behavior changes.
- Keep runtime dependencies in `requirements/conda.txt` and
  `requirements/pip.txt` in sync. Put test and documentation dependencies
  in `requirements/tests.txt` and `requirements/docs.txt`, respectively.
- Add regression tests in `tests/` for changed behavior. For parametrized
  cases, use `pytest.param(..., id="short-description")` and a numbered
  comment explaining the conditions and expected result.

## Before submitting a pull request

- Run `python -m pytest` and `pre-commit run --all-files`. Inspect any
  formatting changes and rerun failed checks.
- For documentation changes, install the dependencies in
  `requirements/docs.txt` and run `python -m sphinx -b html docs/source docs/build/html`.
- Add a news item in `news/<branch-name>.rst` using `news/TEMPLATE.rst`.
  Use the [pull request template](.github/PULL_REQUEST_TEMPLATE/pull_request_template.md)
  to describe the change and report which checks passed, failed, or were skipped.
- Follow [SECURITY.md](SECURITY.md) to report vulnerabilities privately.

See the [Billinge Group standards](https://scikit-package.github.io/scikit-package/programming-guides/billinge-group-standards.html)
for examples of test cases, docstrings and commit messages.
