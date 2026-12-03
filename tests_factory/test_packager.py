import json
import tomllib
from pathlib import Path

import pytest
from jsonschema import ValidationError

from factory import packager
from factory.spec_generator import render_instruction

from .fixtures import BASE_COMMIT, bundle_fixture, spec_fixture

SCHEMA = Path(__file__).resolve().parents[1] / "evidence/harbor-task-schema.json"


def test_package_layout_and_isolation(scratch_path, monkeypatch):
    def fake_archive(repo, command, archive_format, output_arg, commit):
        assert command == "archive" and archive_format == "--format=tar" and commit == BASE_COMMIT
        Path(output_arg.split("=", 1)[1]).write_bytes(b"fixture archive")

    monkeypatch.setattr(packager, "verify_baseline", lambda repo, sha: None)
    monkeypatch.setattr(packager, "git", fake_archive)
    spec = spec_fixture()
    target = scratch_path / spec.slug
    packager.package_task(target, scratch_path / "repo", BASE_COMMIT, SCHEMA, spec,
                          bundle_fixture(), "fixture patch\r\n")
    assert (target / "instruction.md").read_text(encoding="utf-8") == render_instruction(spec)
    assert json.loads((target / "spec.json").read_bytes()) == spec.model_dump()
    assert sorted(p.name for p in (target / "environment").iterdir()) == ["Dockerfile", "upstream.tar"]
    dockerfile = (target / "environment/Dockerfile").read_text(encoding="utf-8")
    assert "install -y --no-install-recommends less" in dockerfile
    assert "addopts" not in dockerfile
    assert "reference.patch" not in dockerfile and "test_feature.py" not in dockerfile
    assert (target / "solution/reference.patch").read_bytes() == b"fixture patch\n"
    assert (target / "tests/upstream.tar").read_bytes() == (target / "environment/upstream.tar").read_bytes()
    assert all(b"\r" not in p.read_bytes() for p in target.rglob("*.sh"))
    with pytest.raises(FileExistsError):
        packager.package_task(target, scratch_path / "repo", BASE_COMMIT, SCHEMA, spec,
                              bundle_fixture(), "fixture")


def test_normalizes_shell_and_docker_lines(scratch_path):
    shell = scratch_path / "test.sh"
    image = scratch_path / "Dockerfile.baseline"
    data = scratch_path / "opaque.tar"
    for path in (shell, image, data):
        path.write_bytes(b"a\r\nb\r")
    packager.enforce_lf(scratch_path)
    assert shell.read_bytes() == image.read_bytes() == b"a\nb\n"
    assert data.read_bytes() == b"a\r\nb\r"


def test_rejects_bom_shell_script(scratch_path):
    (scratch_path / "test.sh").write_bytes(b"\xef\xbb\xbf#!/bin/sh\n")
    with pytest.raises(ValueError, match="without BOM"):
        packager.enforce_lf(scratch_path)


def test_config_validates_against_real_harbor_schema():
    config = tomllib.loads(packager.task_toml(spec_fixture(), BASE_COMMIT))
    packager.validate_task_config(config, SCHEMA)
    config["verifier"]["environment_mode"] = "unexpected"
    with pytest.raises(ValidationError):
        packager.validate_task_config(config, SCHEMA)


@pytest.mark.parametrize(("key", "value"), [("base_commit", "cf19179"), ("license", "MIT"),
                                           ("repository", "https://example.test")])
def test_rejects_hackathon_metadata(key, value):
    config = tomllib.loads(packager.task_toml(spec_fixture(), BASE_COMMIT))
    config["metadata"][key] = value
    with pytest.raises(ValueError, match="pinned Click"):
        packager.validate_task_config(config, SCHEMA)
