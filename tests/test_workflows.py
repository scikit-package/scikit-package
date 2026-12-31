import re
from pathlib import Path

import pytest
import yaml
from cookiecutter.main import cookiecutter

REPO_ROOT = Path(__file__).resolve().parents[1]
RELEASE_SCRIPTS_CALL = re.compile(r"scikit-package/release-scripts/\S+@(\S+)")
TEMPLATE_WORKFLOW_DIR = (
    REPO_ROOT / "{{ cookiecutter.github_repo_name }}" / ".github" / "workflows"
)
PLACEHOLDER = re.compile(r"\{\{\s*(\w+)\s*/")
expected_workflow_names = [
    "build-and-publish-docs-on-dispatch.yml",
    "build-wheel-release-upload.yml",
    "check-news-item.yml",
    "matrix-and-codecov.yml",
    "tests-on-pr.yml",
]


@pytest.mark.parametrize(
    "content, expected_content",
    [
        # Fill in the placeholders of a workflow file with the user input.
        # C1: a placeholder whose key is in the user input, expect the
        #   placeholder to be replaced by the value of that key.
        pytest.param(
            "project: {{ PROJECT/PROJECT_NAME }}\n",
            "project: my-package\n",
            id="known-key",
        ),
        # C2: a placeholder written without spaces, expect the same result
        #   as with spaces.
        pytest.param(
            "project: {{PROJECT/PROJECT_NAME}}\n",
            "project: my-package\n",
            id="no-spaces",
        ),
        # C3: several placeholders, one of them in the middle of a line,
        #   expect each to be replaced by the value of its own key.
        pytest.param(
            "uses: org/repo/_tests-on-pr.yml@{{ VERSION/v0 }}\n"
            "with:\n"
            "  c_extension: {{ C_EXTENSION/false }}\n",
            "uses: org/repo/_tests-on-pr.yml@1.2.3\n"
            "with:\n"
            "  c_extension: true\n",
            id="several-placeholders",
        ),
        # C4: a placeholder whose key is not in the user input, expect the
        #   placeholder to be replaced by its default.
        pytest.param(
            "python_version: {{ PYTHON_VERSION/0 }}\n",
            "python_version: 0\n",
            id="unknown-key-uses-default",
        ),
        # C5: a GitHub expression, which has no default part, expect it to
        #   be left as it is.
        pytest.param(
            "CODECOV_TOKEN: ${{ secrets.CODECOV_TOKEN }}\n",
            "CODECOV_TOKEN: ${{ secrets.CODECOV_TOKEN }}\n",
            id="github-expression-unchanged",
        ),
    ],
)
def test_fill_workflow_placeholders(
    content, expected_content, post_gen_project
):
    workflow_input = {
        "PROJECT": "my-package",
        "C_EXTENSION": "true",
        "VERSION": "1.2.3",
    }
    actual_content = post_gen_project.fill_workflow_placeholders(
        content, workflow_input
    )
    assert actual_content == expected_content


def test_update_workflow(tmp_path, post_gen_project):
    # C1: a directory with a workflow .yml file and another file that both
    #   contain a placeholder, expect only the .yml file to be filled in.
    workflow_file = tmp_path / "tests-on-pr.yml"
    workflow_file.write_text("project: {{ PROJECT/PROJECT_NAME }}\n")
    other_file = tmp_path / "notes.txt"
    other_file.write_text("project: {{ PROJECT/PROJECT_NAME }}\n")

    post_gen_project.update_workflow(tmp_path, {"PROJECT": "my-package"})

    actual_contents = {
        path.name: path.read_text() for path in sorted(tmp_path.iterdir())
    }
    expected_contents = {
        "notes.txt": "project: {{ PROJECT/PROJECT_NAME }}\n",
        "tests-on-pr.yml": "project: my-package\n",
    }
    assert actual_contents == expected_contents


@pytest.mark.needs_repository
def test_template_workflows_use_known_placeholders(post_gen_project):
    # C1: the workflow files shipped in the template, expect the five
    #   caller workflows, and every placeholder key in them to be a key
    #   that the hook fills in, so that no default is ever written.
    actual_workflow_names = sorted(
        path.name for path in TEMPLATE_WORKFLOW_DIR.iterdir()
    )
    assert actual_workflow_names == expected_workflow_names

    actual_keys = {
        key
        for path in TEMPLATE_WORKFLOW_DIR.iterdir()
        for key in PLACEHOLDER.findall(path.read_text(encoding="utf-8"))
    }
    expected_keys = set(post_gen_project.WORKFLOW_INPUT)
    assert actual_keys == expected_keys


@pytest.mark.needs_repository
def test_template_workflows_do_not_call_deprecated_names():
    # C1: the workflow files shipped in the template, expect none of them
    #   to call a reusable workflow by its deprecated on-merge-to-main
    #   name.
    actual_deprecated_calls = [
        path.name
        for path in sorted(TEMPLATE_WORKFLOW_DIR.iterdir())
        if "on-merge-to-main" in path.read_text(encoding="utf-8")
    ]
    expected_deprecated_calls = []
    assert actual_deprecated_calls == expected_deprecated_calls


@pytest.mark.needs_repository
@pytest.mark.parametrize(
    "extra_context, expected_job_inputs",
    [
        # Generate a package and read the inputs that its workflows pass to
        # the reusable workflows in scikit-package/release-scripts.
        # C1: a pure Python package without GUI tests, expect c_extension
        #   and headless to be false.
        pytest.param(
            {},
            {"c_extension": False, "headless": False},
            id="pure-python",
        ),
        # C2: a package with C code and GUI tests, expect c_extension and
        #   headless to be true.
        pytest.param(
            {
                "project_needs_c_code_compiled": "Yes",
                "project_has_gui_tests": "Yes",
            },
            {"c_extension": True, "headless": True},
            id="c-extension-and-gui-tests",
        ),
    ],
)
def test_generated_workflows(
    extra_context, expected_job_inputs, tmp_path, post_gen_project
):
    project = Path(
        cookiecutter(
            str(REPO_ROOT),
            no_input=True,
            extra_context={
                "project_name": "my-package",
                "authorized_maintainer_github_username": "release-user",
                **extra_context,
            },
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
        )
    )
    workflow_dir = project / ".github" / "workflows"
    actual_workflow_names = sorted(
        path.name for path in workflow_dir.iterdir()
    )
    assert actual_workflow_names == expected_workflow_names

    expected_job_inputs = {
        "project": "my-package",
        "maintainer_github_username": "release-user",
        **expected_job_inputs,
    }
    expected_version = post_gen_project.RELEASE_SCRIPTS_VERSION
    for workflow_file in workflow_dir.iterdir():
        content = workflow_file.read_text(encoding="utf-8")
        # Every placeholder is filled in.
        assert PLACEHOLDER.findall(content) == [], workflow_file.name
        for job in yaml.safe_load(content)["jobs"].values():
            # Every job calls the same release of release-scripts.
            actual_version = job["uses"].rpartition("@")[2]
            assert actual_version == expected_version, workflow_file.name
            # Every input that depends on the user input has its value.
            actual_job_inputs = {
                key: value
                for key, value in job["with"].items()
                if key in expected_job_inputs
            }
            assert "project" in actual_job_inputs, workflow_file.name
            assert actual_job_inputs.items() <= expected_job_inputs.items()


@pytest.mark.needs_repository
@pytest.mark.parametrize(
    "relative_dir, pattern",
    [
        # Read the release of scikit-package/release-scripts that the files
        # of this repository call, outside the template.
        # C1: the workflows that scikit-package runs on itself, expect
        #   every call to use the release that the template uses.
        pytest.param(".github/workflows", "*.yml", id="project-workflows"),
        # C2: the workflow snippets in the documentation, expect every
        #   call to use the release that the template uses.
        pytest.param("docs/source", "**/*.rst", id="docs-snippets"),
    ],
)
def test_project_files_call_template_release(
    relative_dir, pattern, post_gen_project
):
    actual_versions = {
        version
        for path in (REPO_ROOT / relative_dir).glob(pattern)
        for version in RELEASE_SCRIPTS_CALL.findall(
            path.read_text(encoding="utf-8")
        )
    }
    expected_versions = {post_gen_project.RELEASE_SCRIPTS_VERSION}
    assert actual_versions == expected_versions
