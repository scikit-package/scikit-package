import json
import subprocess
import sys
from pathlib import Path

import pytest
from cookiecutter.main import cookiecutter

REPO_ROOT = Path(__file__).resolve().parents[1]
# Python then reads and writes text as ASCII unless an encoding is given,
# which stands in for a Windows computer, where the default is not UTF-8.
NON_UTF8_ENVIRONMENT = {
    "LC_ALL": "C",
    "LANG": "C",
    "PYTHONCOERCECLOCALE": "0",
    "PYTHONUTF8": "0",
}
NON_ASCII_NAME = "Zoë Müller"
CONFIG_TEXT = json.dumps(
    {"maintainer_name": NON_ASCII_NAME}, ensure_ascii=False
)


@pytest.mark.needs_repository
def test_generated_namespace_package_keeps_non_ascii_names(tmp_path, mocker):
    # C1: generate a namespace package whose license holder has non-ASCII
    #   letters on a computer whose default text encoding is not UTF-8,
    #   expect the name in the namespace __init__.py, written as UTF-8.
    mocker.patch.dict("os.environ", NON_UTF8_ENVIRONMENT)
    project = Path(
        cookiecutter(
            str(REPO_ROOT),
            no_input=True,
            extra_context={
                "project_name": "diffpy.my-project",
                "license_holders": NON_ASCII_NAME,
            },
            output_dir=str(tmp_path),
            default_config={"replay_dir": str(tmp_path / "replay")},
        )
    )
    namespace_init = project / "src" / "diffpy" / "__init__.py"
    actual_init = namespace_init.read_text(encoding="utf-8")
    assert NON_ASCII_NAME in actual_init


@pytest.mark.parametrize(
    "code, expected_output",
    [
        # Read and write UTF-8 text files with non-ASCII letters on a
        # computer whose default text encoding is not UTF-8. Each case runs
        # in a new Python, which receives the file path and the name.
        # C1: read a .skpkgrc file, expect the name to be read as written.
        pytest.param(
            "print(json.dumps(io.read_skpkg_config(path)))",
            {"maintainer_name": NON_ASCII_NAME},
            id="read-skpkg-config",
        ),
        # C2: read the lines of a text file, expect the file content.
        pytest.param(
            "print(json.dumps(io.read_file(path)))",
            [CONFIG_TEXT],
            id="read-file",
        ),
        # C3: write lines to a text file, expect the file to hold the name
        #   in UTF-8.
        pytest.param(
            "io.write_file(path, [name]);"
            "print(json.dumps(path.read_bytes().decode('utf-8')))",
            NON_ASCII_NAME,
            id="write-file",
        ),
    ],
)
def test_io_reads_and_writes_utf8(code, expected_output, tmp_path, mocker):
    mocker.patch.dict("os.environ", NON_UTF8_ENVIRONMENT)
    text_file = tmp_path / ".skpkgrc"
    text_file.write_text(CONFIG_TEXT, encoding="utf-8")
    setup = (
        "import json, sys;"
        "from pathlib import Path;"
        "from scikit_package.utils import io;"
        "path = Path(sys.argv[1]);"
        "name = json.loads(sys.argv[2]);"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            setup + code,
            str(text_file),
            json.dumps(NON_ASCII_NAME),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    actual_output = json.loads(result.stdout)
    assert actual_output == expected_output
