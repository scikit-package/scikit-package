# Working on {{ cookiecutter.project_name }}

The distribution is `{{ cookiecutter.conda_pypi_package_dist_name }}`. Import it as
`{{ cookiecutter.package_dir_name }}`. Its source is in `src/{{ cookiecutter.package_dir_name | replace('.', '/') }}/`.

Apply the [Billinge Group coding standards](https://scikit-package.github.io/scikit-package/programming-guides/billinge-group-standards.html)
below to code, tests, documentation, commits and pull requests unless the
project or the task specifies otherwise.

## Development environment

Work from the repository root. Reuse an existing environment that meets
`requires-python` in `pyproject.toml`. To set up a new one, run

```sh
conda create -n {{ cookiecutter.conda_pypi_package_dist_name }}-env -c conda-forge python={{ cookiecutter.maximum_supported_python_version }} pip setuptools setuptools-git-versioning pre-commit --file requirements/conda.txt --file requirements/tests.txt{% if cookiecutter.project_needs_c_code_compiled == "Yes" %} --file requirements/build.txt{% endif %}
conda activate {{ cookiecutter.conda_pypi_package_dist_name }}-env
python -m pip install -e . --no-deps --no-build-isolation
```

## Before implementing a change

1. Identify the behavior the user expects. Check callers, tests and
   documentation for existing guarantees, especially for public APIs,
   command-line options and file formats.
2. Search for a similar implementation. Follow the architecture, names,
   coding style, test patterns and documentation style used nearby. If
   several patterns exist, use the one most common in the affected module.
3. **Write the test first** for a new feature or a bug fix. Run the focused
   test and confirm that it fails because the behavior is missing or wrong.
   A failure during import or setup does not establish that.
4. Make the smallest change that satisfies the test. Rerun it, then check
   related behavior. Preserve backward compatibility unless a breaking
   change was explicitly requested.

Keep unrelated refactoring out of the diff and preserve other people's
edits. Explain significant design decisions and any impact on existing users.

## Python conventions

- Write idiomatic Python. Follow PEP 8 and the project's Black, isort and
  Flake8 settings. Keep Python lines within 79 characters.
- Prefer clear code and use comments to explain non-obvious decisions.
  Avoid unnecessary blank lines, imports and boilerplate such as
  `from __future__ import annotations` when the project does not need it.
- Start function and method names with verbs, for example `compute_mean`,
  `get_overlap_score` and `find_orientation_angle`.
- Choose concise names that identify the quantity or role. Reserve single
  letters for short numerical expressions where their meaning is clear.
  Assign the result to a descriptive variable before returning it.
- Use `pathlib.Path` for paths and join components with `/`, as in
  `output_dir / "profile.csv"`.

### Naming files and projects

- Use hyphens in project, repository and branch names (`my-project`,
  `feature/new-parser`) and CLI options (`--output-file`).
- Use hyphens in documentation, Markdown, YAML and image filenames, such
  as `getting-started.rst`, `release-notes.md`, `run-tests.yml` and `sample-plot.png`.
- Use underscores in Python package and module names and Python filenames,
  for example `my_project.file_reader` and `test_file_reader.py`. Keep the
  dots that separate namespace components.
- Follow tool-specific naming requirements for files such as `AGENTS.md`,
  `.pre-commit-config.yaml` and `pyproject.toml`.

### Error messages

Write for users who may have no programming experience. First explain what
went wrong, naming the relevant input or option. Then give a concrete action
the user can take to fix it. For example, a conflict between two options
could produce this message.

```text
Both release and pre-release were selected.
Please select only one of these options and try again.
```

## Unit tests

Tests in `tests/` document intended behavior. A reader should be able to
understand each case without reading the implementation. When an existing
test fails, compare its expectation with the documented behavior and the
reported problem. Fix the implementation if it violates that behavior.
Change the expectation only when you can explain why it was wrong or why
the intended behavior changed.

### Organizing cases

1. List the distinct behaviors before writing the test. Include normal
   inputs, boundary cases and relevant errors. Give each case a purpose.
2. Describe the behavior above the group. Order similar cases from common
   inputs to edge cases. Start comments with a capital letter.
3. Use `@pytest.mark.parametrize` for cases with the same test logic. If
   the test needs an `if` to decide what to assert, split it into separate
   tests. Move reusable fixtures into `tests/conftest.py`.
4. Put a numbered scenario (`# C1:`, `# C2:`, ...) and a separate
   `# Expected:` comment beside each case. Give each `pytest.param` a short,
   hyphenated ID so a failure identifies the case and `pytest -k` can select it.
5. Name the inputs and results precisely, for example `input_profile`,
   `input_metadata`, `actual_xarray` and `expected_xarray`. Prefer a direct
   comparison such as `assert actual_profile == expected_profile` when
   equality is appropriate.

The tests below specify the behavior of `compute_mean` before its
implementation. An empty sample needs a separate exception assertion.

```python
import pytest


# Check the arithmetic mean of nonempty samples.
@pytest.mark.parametrize(
    "samples, expected_mean",
    [
        # C1: Average two measurements.
        # Expected: Preserve the fractional part of the mean.
        pytest.param([1, 2], 1.5, id="fractional-mean"),
        # C2: Average measurements of opposite sign and equal magnitude.
        # Expected: The two measurements cancel each other.
        pytest.param([-3, 3], 0.0, id="zero-mean"),
        # C3: Supply a single measurement.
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

### Docstrings

- Give public functions, methods and classes complete NumPy-style
  docstrings. Private helpers can use shorter descriptions.
- Start with one imperative sentence, such as "Return a dictionary."
  Omit the function name and parameter names from the summary.
- After a blank line, explain any assumptions or details a caller needs.
  Include `Parameters`, `Attributes` and `Returns` where applicable. Start
  each description with "The". Use `Raises` to describe each relevant
  exception and the condition that triggers it.

This implementation satisfies the tests above.

```python
def compute_mean(samples: list[float]) -> float:
    """Compute the arithmetic mean.

    Each measurement has equal weight. The result can be fractional
    even when all measurements are integers.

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

### Tutorials

Update `docs/source/` when user-facing behavior changes. Use the project's
existing tools. Give each step a command, a working directory and a way
to check the result. For example, to run one of the cases above, follow
these steps.

1. Save both Python blocks above in a temporary file named `test_mean.py`.
2. From the directory containing that file, run
   `python -m pytest -q test_mean.py -k fractional-mean`.
3. Check that pytest reports `1 passed, 3 deselected`.

## Dependencies and shared infrastructure

- Keep runtime dependencies in `requirements/conda.txt` and
  `requirements/pip.txt` in sync. Put test and documentation dependencies
  in `requirements/tests.txt` and `requirements/docs.txt`, respectively.
- Fix shared tooling problems at their source. Check how a change affects
  existing installations, downstream packages and developer workflows.
  Document any migration steps.
- Favor designs that are easy to maintain. Introduce an abstraction only
  when it simplifies the code. When runtime is not a bottleneck, prioritize
  reducing the work required to develop, test and maintain the package.

## GitHub workflow

### Commit messages

Use a Conventional Commits prefix and a concise subject. Identify what
changed and where. Explain the reason in the body when it is not obvious.
Choose the prefix that describes the main change.

```text
feat: add a profile reader
fix: reject empty samples in compute_mean
docs: update the installation tutorial
style: format the parser tests
refactor: simplify metadata parsing
perf: reduce memory use during refinement
test: cover fractional means
chore: update development tools
build: declare the wheel build requirements
ci: run tests on Windows
revert: undo the parser refactor
release: prepare version 1.2.0
skpkg: update the scikit-package template
```

Use `git mv` for moves and `git rm` for tracked deletions. Use
`git restore <path>` only for unstaged edits you intend to discard.
Use `git revert` to undo published commits. Do not force push.

### Pull requests

- Keep each PR small and focused on one issue. Suggest creating an issue
  if none exists. Split independent changes into separate PRs.
- Add a news item in `news/<branch-name>.rst` using `news/TEMPLATE.rst`.
- Run `python -m pytest` and `pre-commit run --all-files`. Inspect any
  formatting changes and rerun failed checks.
- For documentation changes, install the dependencies in
  `requirements/docs.txt` and run `python -m sphinx -b html docs/source docs/build/html`.
- Use the [pull request template](.github/PULL_REQUEST_TEMPLATE/pull_request_template.md).
  Link the issue with `Closes #<number>` when the PR resolves it. Describe
  the problem, the change in behavior and the checks that passed, failed or
  were skipped. Include sample inputs and outputs or screenshots when useful.
- Review the diff yourself before requesting review. Address each review
  comment before requesting another review. Suggest a separate issue for
  unrelated work that comes up during review.
- Follow [SECURITY.md](SECURITY.md) to report vulnerabilities privately.
