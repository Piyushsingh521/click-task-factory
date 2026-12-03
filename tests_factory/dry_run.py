"""Package a static test fixture using the real pinned tree, then lint it."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from factory.harbor_runner import lint
from factory.packager import package_task

from .fixtures import bundle_fixture, spec_fixture


def main():
    root = Path(__file__).resolve().parents[1]
    evidence = root / "evidence"
    baseline = json.loads((evidence / "baseline.json").read_bytes())
    with TemporaryDirectory(prefix="innodata-dry-run-") as temp:
        spec = spec_fixture()
        task = package_task(Path(temp) / spec.slug, root / "vendor/click",
                            baseline["repository"]["base_commit"],
                            evidence / "harbor-task-schema.json", spec, bundle_fixture(),
                            "# Static packaging fixture. No solution is applied.\n")
        log = evidence / "runs" / "factory-dry-run-lint.json"
        lint(task, log)
        print(f"Harbor lint passed: {log.relative_to(root)}")


if __name__ == "__main__":
    main()
