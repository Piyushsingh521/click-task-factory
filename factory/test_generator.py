import ast
import re

from pydantic import Field

from .repo_indexer import prompt_context
from .spec_generator import ContractModel, TaskSpec, render_instruction

FEATURE_NODE = re.compile(r"^/tests/test_feature\.py::(test_[a-zA-Z0-9_]+)$")


class FeatureCase(ContractModel):
    nodeid: str
    requirements: list[str] = Field(min_length=1)


class TestBundle(ContractModel):
    feature_source: str = Field(
        min_length=1,
        description="Complete Python pytest source code for /tests/test_feature.py (must contain Python imports and def test_... functions, NOT a file path).",
    )
    fail_to_pass: list[FeatureCase] = Field(min_length=2, max_length=24)
    pass_to_pass: list[str] = Field(
        min_length=2,
        max_length=18,
        description="Regression test nodeids: MUST include at least 1 upstream nodeid from repo_index.upstream_tests AND at least 1 legacy '/tests/test_feature.py::test_...' function defined in feature_source.",
    )


def _strip_code_fence(source: str) -> str:
    stripped = source.strip()
    if "\n" not in stripped and "\\n" in stripped:
        stripped = stripped.replace("\\n", "\n")
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip() + "\n"
    return stripped + "\n"


def validate_tests(bundle: TestBundle, repo_index: dict, spec: TaskSpec):
    bundle.feature_source = _strip_code_fence(bundle.feature_source)
    try:
        tree = ast.parse(bundle.feature_source)
    except SyntaxError as exc:
        raise ValueError(
            f"Invalid Python syntax in feature_source: {exc.msg} (line {exc.lineno}): {bundle.feature_source[:200]!r}"
        ) from exc
    functions = {node.name for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")}
    if not functions:
        raise ValueError(
            f"Generated tests must define at least one test_ function: {bundle.feature_source[:150]!r}"
        )
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            if any(n.split(".")[0] in {"socket", "requests", "urllib", "http", "subprocess", "ftplib",
                                     "httpx", "aiohttp", "ssl", "telnetlib", "paramiko"} or
                   n.startswith(("click._", "click.parser")) for n in names):
                raise ValueError("Generated tests use a private Click module or forbidden client")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_") and not (node.attr.startswith("__") and node.attr.endswith("__")):
            raise ValueError("Generated tests must use public API")
    required = {req.id for req in spec.requirements}
    covered = set()
    feature_names = set()
    for case in bundle.fail_to_pass:
        if case.nodeid in functions:
            case.nodeid = f"/tests/test_feature.py::{case.nodeid}"
        match = FEATURE_NODE.fullmatch(case.nodeid)
        if not match or match[1] not in functions or match[1] in feature_names:
            raise ValueError("Feature manifest must name unique top-level test functions")
        feature_names.add(match[1])
        covered.update(case.requirements)
    if covered != required:
        raise ValueError("Feature manifest must cover exactly the locked requirements")

    upstream = set(repo_index["upstream_tests"])
    legacy = set()
    upstream_count = 0
    if len(set(bundle.pass_to_pass)) != len(bundle.pass_to_pass):
        raise ValueError("Duplicate regression test")
    for name in bundle.pass_to_pass:
        if name in upstream:
            upstream_count += 1
        elif (match := FEATURE_NODE.fullmatch(name)) and match[1] in functions - feature_names:
            legacy.add(match[1])
        else:
            raise ValueError("Regression manifest contains an unknown or overlapping test")
    if not upstream_count or not legacy or functions != legacy | feature_names:
        raise ValueError("Require both upstream and legacy cases and classify every generated test")
    return bundle


def generate_tests(client, repo_index: dict, spec: TaskSpec, instruction: str, *,
                   retry_feedback: dict | None = None):
    if instruction != render_instruction(spec):
        raise ValueError("Instruction differs from the locked specification")
    bundle = client.ask(
        "tests",
        "Independently design pytest tests from the locked contract and upstream index. Use public "
        "Click APIs and import CliRunner from click.testing. No network, credentials, shell processes, "
        "implementation inspection, monkeypatching Click internals, skipping or xfail. Use unparameterized "
        "top-level test functions with assertions. Import only baseline APIs at module scope. Check a "
        "missing new keyword with assert \"keyword\" in inspect.signature(public_callable).parameters "
        "before passing it, and a missing method or class with assert hasattr(public_owner, \"name\") "
        "before resolving or invoking it. Put these guards inside the test before any affected "
        "decorator or invocation, so the unmodified baseline "
        "collects cleanly and each feature case fails with AssertionError. Check normal behavior and "
        "meaningful edge cases. Name new cases /tests/test_feature.py::test_name; map each to one "
        "or more REQ IDs. Include real upstream node IDs from the index and separate legacy tests "
        "from the generated file in pass_to_pass. Do not choose tests that skip on Linux. "
        "When comparing --help output between two commands, pass the same prog_name to both commands. "
        "When checking a new keyword argument via inspect.signature, inspect the class __init__ "
        "(e.g. click.Option.__init__ or click.Parameter.__init__), NEVER click.option or click.argument. "
        "When comparing CompletionItem results, compare item.value (or (item.value, item.type)), not raw CompletionItem equality. "
        "Never instantiate click.Parameter(...) directly (it is an ABC); instantiate click.Option or click.Argument.",
        {**{"repo_index": prompt_context(repo_index, "tests", spec.baseline_symbols), "spec": spec.model_dump(), "instruction": instruction}, **({"retry_feedback": retry_feedback} if retry_feedback else {})},
        TestBundle,
    )
    return validate_tests(bundle, repo_index, spec)
