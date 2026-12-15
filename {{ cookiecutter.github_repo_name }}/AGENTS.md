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

## Before changing code

- Read the nearby code, tests and documentation. Search for similar
  implementations and follow the closest established pattern.
- Keep the change focused on one issue. Preserve unrelated edits and
  backward compatibility unless the task explicitly requires an API change.
- For a new feature or bug fix, **write the test first**. Run it and confirm
  that it fails for the expected reason. Implement the change, then rerun
  the test. Investigate unexpected failures before changing any assertion.
- Fix shared tooling problems at their source. Introduce an abstraction
  only when it makes the code easier to understand or maintain.

## Python and naming conventions

- Follow PEP 8 and the project's Black, isort and Flake8 settings.
  Keep Python lines within 79 characters. Avoid boilerplate and redundant
  comments. Explain design decisions that the code alone cannot convey.
- Use hyphens for project, repository and branch names, CLI options
  (`--output-file`) and filenames such as `getting-started.rst`,
  `release-notes.md`, `run-tests.yml` and `sample-plot.png`.
- Use underscores in Python import names and filenames, such as
  `file_reader` and `test_file_reader.py`. Respect tool-specific names
  such as `AGENTS.md`.
- Start function and method names with verbs, such as `compute_mean`.
  Give parameters, intermediate values and returned results descriptive
  names. Use `pathlib.Path` for file paths.
- Explain errors in plain language. Tell the user what went wrong and how
  to correct it.
- Keep runtime dependencies in `requirements/conda.txt` and
  `requirements/pip.txt` in sync. Put test and documentation dependencies
  in `requirements/tests.txt` and `requirements/docs.txt`, respectively.

## Writing tests

Write tests in `tests/`. Describe the behavior before each group and order
cases from common inputs to edge cases. Group cases that share setup and
assertions with `@pytest.mark.parametrize`. Split tests when grouping would
require conditional logic. Put shared fixtures in `tests/conftest.py`.

Number the cases (`C1`, `C2`, ...) and state the expected result for each.
Start comments with a capital letter. Give each `pytest.param` a short,
hyphenated ID and use descriptive `actual_*` and `expected_*` names.
These tests describe the `compute_mean` example in the next section.

```python
import pytest


# Check the arithmetic mean of nonempty samples.
@pytest.mark.parametrize(
    "samples, expected_mean",
    [
        # C1: Average two measurements.
        # Expected: Preserve the fractional part of the mean.
        pytest.param([1, 2], 1.5, id="fractional-mean"),
        # C2: Supply a single measurement.
        # Expected: Return that measurement.
        pytest.param([3], 3.0, id="single-measurement"),
    ],
)
def test_compute_mean(samples, expected_mean):
    actual_mean = compute_mean(samples)
    assert actual_mean == expected_mean


def test_compute_mean_empty():
    # C1: Supply no measurements.
    # Expected: Explain how to correct the input.
    with pytest.raises(ValueError, match="Provide at least one measurement"):
        compute_mean([])
```

## Documentation

Write NumPy-style docstrings for public functions and classes. Start with
a one-line imperative summary that omits the function name. Add details
as needed, then document parameters, returns and relevant exceptions.
Begin parameter, attribute and return descriptions with "The". Private
helpers can use shorter docstrings.

```python
def compute_mean(samples):
    """Compute the arithmetic mean.

    Parameters
    ----------
    samples : list of float
        The measurements to average.

    Returns
    -------
    float
        The arithmetic mean of the measurements.

    Raises
    ------
    ValueError
        If the sample is empty.
    """
    if not samples:
        raise ValueError("Empty sample. Provide at least one measurement.")
    mean = sum(samples) / len(samples)
    return mean
```

Update `docs/source/` when user-facing behavior changes. Write tutorials as
steps with runnable commands and expected output. Use existing project tools.

## Checks and pull requests

- Run `python -m pytest` and `pre-commit run --all-files`. Inspect any
  formatting changes and rerun failed checks.
- For documentation changes, install the dependencies in
  `requirements/docs.txt` and run `python -m sphinx -b html docs/source docs/build/html`.
- Use Conventional Commits prefixes such as `feat:`, `fix:`, `test:` and
  `docs:`. Use `skpkg:` for scikit-package maintenance. Keep the subject
  concise and explain what changed, where and why.
- Use `git mv` for moves and `git rm` for tracked deletions. Use `git restore`
  only for unstaged edits you intend to discard. Undo published commits
  with `git revert` and avoid force pushes.
- Add a news item in `news/<branch-name>.rst` using `news/TEMPLATE.rst`.
- Keep each PR small and link the issue it addresses. If there is no issue,
  suggest creating one. Use the [pull request template](.github/PULL_REQUEST_TEMPLATE/pull_request_template.md)
  to show important inputs, outputs and test results, including skipped checks.
- Review the diff before requesting review. Address all feedback before
  requesting another review and suggest separate issues for unrelated work.
- Follow [SECURITY.md](SECURITY.md) to report vulnerabilities privately.

See the [Billinge Group standards](https://scikit-package.github.io/scikit-package/programming-guides/billinge-group-standards.html)
for examples of test cases, docstrings and commit messages.
