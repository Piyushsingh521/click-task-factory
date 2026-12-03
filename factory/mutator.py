import re
from pathlib import Path

from pydantic import Field

from .patch_generator import EDIT_INSTRUCTIONS, PatchPlan, build_patch
from .repo_indexer import prompt_context
from .spec_generator import ContractModel, TaskSpec


class Mutant(PatchPlan):
    rationale: str = Field(min_length=1)
    requirement: str


class Mutations(ContractModel):
    mutants: list[Mutant] = Field(min_length=2, max_length=5)


def generate_mutants(client, repo: Path, repo_index: dict, spec: TaskSpec, reference_patch: str, *,
                     retry_feedback: dict | None = None):
    proposals = client.ask(
        "mutants",
        "Propose distinct, plausible incorrect implementations of this new behavior, one independent "
        "fault per mutant. Include a rationale and which numbered requirement would detect it. "
        "Retain the same public signatures and legacy behavior. Do not delete the feature outright. "
        "Every edit is relative to the source AFTER applying the reference patch. " + EDIT_INSTRUCTIONS,
        {**{"repo_index": prompt_context(repo_index, "mutants", spec.baseline_symbols), "spec": spec.model_dump(), "reference_patch": reference_patch}, **({"retry_feedback": retry_feedback} if retry_feedback else {})},
        Mutations,
    )
    variants = []
    requirements = {req.id for req in spec.requirements}
    for mutant in proposals.mutants:
        req_id = mutant.requirement.strip()
        if req_id not in requirements:
            if m := re.search(r"(?:REQ-?)?0*(\d+)", req_id, re.IGNORECASE):
                candidate = f"REQ-{int(m[1])}"
                if candidate in requirements:
                    req_id = candidate
        if req_id not in requirements:
            raise ValueError(f"Mutant references an unknown requirement: {mutant.requirement!r}")
        patch = build_patch(repo, repo_index["base_commit"], mutant, starting_patch=reference_patch)
        if any(patch == previous["patch"] for previous in variants):
            raise ValueError("Mutant patches must be distinct")
        variants.append({"patch": patch, "rationale": mutant.rationale, "requirement": req_id})
    return variants
