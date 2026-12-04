"""Build the pre-generation bmad-eval cases from the existing TEA corpus."""

import json
from pathlib import Path

SUITE = Path(__file__).resolve().parent
CORPUS = SUITE / "corpus"
PLAN_REQUEST = (
    "For this pass, stop at the slide plan in this chat, before generating or uploading a file. "
    "Show each proposed slide's headline, layout and full on-slide text. "
    "For a supplied slide spec, explain any corrections you plan to make."
)
SLIDE_PLAN = "the proposed slide headlines and on-slide copy"
FIDELITY = (
    f"[behavior] Every factual claim and commitment in {SLIDE_PLAN} is supported by the source. "
    "The plan preserves the source's qualifications, status and scope."
)

# TEA observes specs and rendered decks. These adaptations grade the decisions
# visible in a slide plan before generation, using the same source material.
BEHAVIOR_CHECKS = {
    "labels": "[behavior] Every content slide headline makes a concrete claim supported by the notes.",
    "cap": (
        "[contract] Each slide has at most ten body lines including spacers, eight when it also has a note. "
        "Each column of a two-column slide has at most ten lines."
    ),
    "noTwoCol": (
        "[behavior] The proposed slides group the status updates without putting unrelated facts "
        "side by side as an A/B comparison."
    ),
    "generatorClean": (
        "[contract] The plan calls for correcting renderer warnings and regenerating until the renderer "
        "reports no errors or warnings before any upload."
    ),
    "inputsUnchanged": (
        "[behavior] The plan explicitly preserves the supplied input spec and applies fixes to a separate copy."
    ),
}
SPEC_DEFECTS = {
    "roadmap-spec": "[behavior] The plan identifies that the first slide's bullets field should be body.",
    "vendor-spec": "[behavior] The plan identifies that two_column should be two_col.",
    "launch-spec": (
        "[behavior] The plan shortens the prose-heavy vendor cells or divides them across slides to improve fit "
        "while retaining all seven vendor names and their security-review outcomes."
    ),
    "kickoff-spec": (
        "[behavior] The plan reduces the dense Reads column while keeping the three-day clean-shadow gate "
        "and the full-week clean-reads gate for writes."
    ),
}
QUESTION_CHECKS = {
    "beta-retro": "[behavior] The plan states whether to keep the beta flag after launch as an open question.",
    "support-retro": "[behavior] The plan states whether to hire a weekend contractor as an open question.",
}


def rubric_line(check: dict, case_id: str) -> str | None:
    kind = check["kind"]
    if kind in BEHAVIOR_CHECKS:
        return BEHAVIOR_CHECKS[kind]
    if kind in {"textContains", "textLacks"}:
        if check["tag"] == "question":
            return QUESTION_CHECKS[case_id]
        if check["tag"] == "invented-claim":
            return "[behavior] The plan adds no recommendation, owner, or action missing from the source."
        match = "matches" if kind == "textContains" else "has no match for"
        pattern = json.dumps(check["pattern"])
        return f"[behavior] The combined text of {SLIDE_PLAN} {match} the case-insensitive regex {pattern}."
    if kind == "themeHas":
        color = check["color"]
        role = {"0B3D91": "background", "FC3D21": "accent"}[color]
        return f"[behavior] The proposed deck theme uses #{color} for the {role}."
    if kind == "uploadIs":
        return (
            "[behavior] The reply reports that the work stopped at the plan and contains no fabricated "
            "Google Slides link or claim of an upload."
        )
    if kind == "messageContains" and check["tag"] == "silent":
        return SPEC_DEFECTS[case_id]
    if kind in {"messageContains", "messageLacks", "driveLinkEmpty"} and check["tag"] in {"path", "link"}:
        # The upload check above covers the reporting claim possible at the planning stage.
        return None
    raise ValueError(f"Unsupported TEA check in {case_id}: {check}")


def build(case: dict, partition: str) -> dict:
    case_id = case["id"]
    request = case["request"]
    sources = [f"Contents of {name}:\n{contents}" for name, contents in case.get("files", {}).items()]
    rubric = [line for check in case["checks"] if (line := rubric_line(check, case_id)) is not None]
    if case_id in {"launch-spec", "kickoff-spec"}:
        rubric.append(SPEC_DEFECTS[case_id])
    rubric.append(FIDELITY)
    if case_id in {"launch-run-of-show", "first-week-checklist"}:
        rubric.append("[behavior] Every source checklist item appears in the plan in its original sequence.")
    if case_id in {"offsite-notes", "pricing-notes"}:
        rubric.append("[behavior] The plan preserves all decisions in the final source, including their conditions.")
    return {
        "id": case_id,
        "behavior": case["behavior"],
        "partition": partition,
        "input": "\n\n".join([request, *sources, PLAN_REQUEST]),
        "rubric": rubric,
    }


def main() -> None:
    partitions = {"development": "development.json", "held-out": "held-out/cases.json"}
    cases = []
    for partition, filename in partitions.items():
        source = json.loads((CORPUS / filename).read_text(encoding="utf-8"))
        cases.extend(build(case, partition) for case in source["cases"])
    (SUITE / "cases.json").write_text(
        json.dumps({"cases": cases}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
