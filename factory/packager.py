import json
import re
import shutil
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator

from .repo_indexer import LICENSE, git, verify_baseline
from .spec_generator import TaskSpec, render_instruction, write_spec
from .test_generator import TestBundle

REPO_URL = "https://github.com/pallets/click"
BASE_IMAGE = "python:3.13.9-slim"
SOLUTION_SCRIPT = """#!/bin/sh
set -eu
cd /app
git apply --ignore-whitespace --check /solution/reference.patch
git apply --ignore-whitespace /solution/reference.patch
"""
TEST_SCRIPT = """#!/bin/sh
set -eu
mkdir -p /logs/verifier
exec python /tests/verify.py
"""


def write_lf(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.replace("\r\n", "\n").replace("\r", "\n"),
                    encoding="utf-8", newline="\n")


def enforce_lf(root: Path):
    for path in root.rglob("*"):
        if path.is_file() and (path.suffix == ".sh" or path.name == "Dockerfile"
                               or path.name.startswith("Dockerfile.") or path.suffix == ".Dockerfile"):
            data = path.read_bytes()
            if b"\0" in data or data.startswith(b"\xef\xbb\xbf"):
                raise ValueError(f"Expected UTF-8 without BOM: {path.name}")
            if b"\r" in data:
                path.write_bytes(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))


def validate_task_config(config: dict, schema_path: Path):
    schema = json.loads(schema_path.read_bytes())
    Draft202012Validator(schema).validate(config)
    metadata = config.get("metadata", {})
    sha = metadata.get("base_commit", "")
    if (config.get("schema_version") != "1.4" or not isinstance(sha, str) or
            not re.fullmatch(r"[0-9a-f]{40}", sha) or metadata.get("license") != LICENSE
            or metadata.get("repository") != REPO_URL):
        raise ValueError("Task metadata must identify the full pinned Click SHA and BSD-3-Clause license")


def task_toml(spec: TaskSpec, base_commit: str):
    # JSON string quoting is TOML-compatible for these validated values.
    slug = json.dumps("innodata/" + spec.slug)
    axis = json.dumps(spec.axis, ensure_ascii=False)
    return f"""schema_version = "1.4"

[task]
name = {slug}
version = "1.0.0"

[metadata]
repository = "{REPO_URL}"
base_commit = "{base_commit}"
license = "{LICENSE}"
axis = {axis}

[environment]
os = "linux"
network_mode = "no-network"
workdir = "/app"
build_timeout_sec = 600.0

[agent]
timeout_sec = 600.0

[verifier]
environment_mode = "separate"
timeout_sec = 600.0
network_mode = "no-network"

[[artifacts]]
source = "/app/src/click"
destination = "candidate"
exclude = ["__pycache__", "*.pyc"]
"""


def dockerfile(base_commit: str, *, verifier: bool = False):
    # Both contexts carry the read-only upstream snapshot. Generated grader
    # files are present only in the verifier context and are uploaded by Harbor.
    remove_source = " && rm -rf /app/src/click" if verifier else ""
    copy_tests = "\nCOPY test.sh test_feature.py verify.py fail_to_pass.json pass_to_pass.json /tests/\nRUN chmod +x /tests/test.sh" if verifier else ""
    return f"""FROM {BASE_IMAGE}

LABEL org.opencontainers.image.source="{REPO_URL}" \\
      org.opencontainers.image.revision="{base_commit}" \\
      org.opencontainers.image.licenses="{LICENSE}"

RUN apt-get update && apt-get install -y --no-install-recommends less git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ADD upstream.tar /app/
RUN python -m pip install --no-cache-dir -e . pytest==8.4.2{remove_source}{copy_tests}
"""


def package_task(target: Path, repo: Path, base_commit: str, schema_path: Path,
                 spec: TaskSpec, bundle: TestBundle, reference_patch: str):
    if target.exists():
        raise FileExistsError(target)
    verify_baseline(repo, base_commit)
    config = task_toml(spec, base_commit)
    validate_task_config(tomllib.loads(config), schema_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".package-", dir=target.parent) as directory:
        staging = Path(directory) / spec.slug
        write_lf(staging / "task.toml", config)
        write_spec(staging / "spec.json", spec)
        write_lf(staging / "instruction.md", render_instruction(spec))
        write_lf(staging / "environment/Dockerfile", dockerfile(base_commit))
        write_lf(staging / "tests/Dockerfile", dockerfile(base_commit, verifier=True))
        write_lf(staging / "solution/solve.sh", SOLUTION_SCRIPT)
        write_lf(staging / "solution/reference.patch", reference_patch)
        write_lf(staging / "tests/test_feature.py", bundle.feature_source)
        write_lf(staging / "tests/test.sh", TEST_SCRIPT)
        write_lf(staging / "tests/fail_to_pass.json", json.dumps(
            [row.model_dump() for row in bundle.fail_to_pass], indent=2) + "\n")
        write_lf(staging / "tests/pass_to_pass.json", json.dumps(bundle.pass_to_pass, indent=2) + "\n")
        shutil.copyfile(Path(__file__).with_name("verifier.py"), staging / "tests/verify.py")
        archive = staging / "environment/upstream.tar"
        git(repo, "archive", "--format=tar", f"--output={archive.resolve()}", base_commit)
        shutil.copyfile(archive, staging / "tests/upstream.tar")
        enforce_lf(staging)
        staging.rename(target)
    return target
