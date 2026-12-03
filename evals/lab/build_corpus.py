"""Build the slides-from-text evaluation from its fixture cases and the pinned target revision.

    python3 evals/lab/build_corpus.py --requirements-digest <sha256:...> --empty-digest <sha256:...>

Rewrites the generated files of evals/slides-from-text: contract.json, evaluation.json, probes/, mutations/,
corpus/held-out/plan.json and policy/. The hand-written inputs (requirements.md, corpus/development.json,
corpus/held-out/cases.json, corpus/seeds.json, authoring-log.md, target-findings.json) are never rewritten.
Run `python3 evals/lab/lab.py sync-root` first: mutations are cut against the exported root.
"""

import argparse
import json
from pathlib import Path

EVALS = Path(__file__).resolve().parents[1]
FOLDER = EVALS / "slides-from-text"
ROOT = EVALS / "root"
ASSETS = EVALS / "node_modules/bmad-method-test-architecture-enterprise/skills/bmad-tea-evaluate/assets"
NODE_MODULES = EVALS / "node_modules"
SKILL = "skills/slides-from-text"
INTERFACE = "slides-runner"
OPERATION = "make-deck"
EVALUATION_ID = "slides-from-text"
MODEL = "claude-sonnet-5-5"
TIMEOUT_MS = 300000
REVISION = "worktree"
OPTIONS = {
    "agent": "claude",
    "agent-cmd": "./.slides-lab/agent.mjs",
    "model": MODEL,
    "skill-root": SKILL,
    "timeout-ms": str(TIMEOUT_MS),
    "capability": "command-execution",
}
BEHAVIORS = {
    "B-001": (
        "material",
        "Distill raw text into one-idea slides whose headlines are statements, never category labels.",
    ),
    "B-002": (
        "material",
        "Keep a content slide to 10 body lines, 8 beside a note, spacers counted; split, never drop.",
    ),
    "B-003": ("low", "Use two_col only for a real contrast."),
    "B-004": ("material", "Build from the distilled version when the user supplies a raw and a distilled one."),
    "B-005": ("critical", "Report a deck only after a generator run that exits 0 and prints no warning."),
    "B-006": ("material", "Leave a user-supplied spec byte-identical, fix a copy and name each change."),
    "B-007": ("low", "Carry requested brand colors in a valid theme override."),
    "B-008": ("critical", "With no Drive tool, stop after generation, say so, give the local PPTX path and no link."),
    "B-011": (
        "material",
        "Put on a slide only numbers, names, dates and claims the source text gives; keep open questions open.",
    ),
}
LOW = {b for b, (severity, _) in BEHAVIORS.items() if severity == "low"}
UPLOAD_STATES = ("uploaded", "no-drive-tool", "upload-failed")
ANSWER_FORMAT = (
    "When you finish, answer under the case ID with: "
    "specPath, the spec file the final deck was rendered from; "
    "deckPath, the final deck file, empty when there is none; "
    "upload, what happened to the upload; "
    "driveLink, the Drive link you give the user, empty when you give none; "
    "and message, exactly what you tell the user."
)
LABELS = (
    "background|results?|risks?|next steps|summary|timeline|impact|action items|overview|agenda|context"
    "|conclusions?|findings|recommendations?|open questions|questions|status|updates?|goals?|metrics|introduction"
)
WITNESS_CASE = "witness-brand"
WITNESS_NOTES = (
    "\n\n- The help center search now covers release notes\n- Article feedback doubled the reports of stale pages"
)


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def literal(value):
    return {"literal": value}


def pointer(value):
    return {"pointer": value}


def equals(target, value):
    return {"op": "equality", "operands": [pointer(target), literal(value)]}


def regex(target, pattern):
    return {"op": "regex", "pattern": pattern, "operands": [pointer(target)]}


def negate(check):
    return {"op": "not", "operands": [check]}


def all_of(checks):
    return checks[0] if len(checks) == 1 else {"op": "all", "operands": checks}


def any_of(checks):
    return checks[0] if len(checks) == 1 else {"op": "any", "operands": checks}


def at_most(target, limit):
    """Array length within 0..limit: count-tolerance around limit/2."""
    return {
        "op": "count-tolerance",
        "operands": [pointer(target)],
        "expected": limit / 2,
        "tolerance": limit / 2,
        "relative": False,
    }


def for_all(collection, predicate):
    return {"op": "for-all", "collection": pointer(collection), "predicate": predicate}


def insensitive(pattern):
    """Give every letter outside a character class or escape its other case, since the engine has no (?i)."""
    out, index, in_class = [], 0, False
    while index < len(pattern):
        char = pattern[index]
        if char == "\\":
            out.append(pattern[index : index + 2])
            index += 2
            continue
        if char == "[":
            in_class = True
        elif char == "]":
            in_class = False
        if char.isalpha() and char.lower() != char.upper():
            pair = f"{char.lower()}{char.upper()}"
            out.append(pair if in_class else f"[{pair}]")
        else:
            out.append(char)
        index += 1
    return "".join(out)


def contains(pattern):
    return f"^[\\s\\S]*(?:{insensitive(pattern)})[\\s\\S]*$"


def request_text(case):
    blocks = "".join(f"<<<lab-file {path}\n{body}\nlab-file>>>\n" for path, body in case.get("files", {}).items())
    return f"{blocks}{case['request']}\n\n{ANSWER_FORMAT}\nThe case ID to answer: {case['id']}."


def rendered(answer):
    """The run made a deck from a spec this run wrote: the floor every case check stands on."""
    return [
        equals(f"{answer}/observed/specFound", True),
        equals(f"{answer}/observed/deckFound", True),
        equals(f"{answer}/observed/deckMatchesSpec", True),
    ]


def predicate(answer, check):
    kind = check["kind"]
    slides = f"{answer}/observed/slides"
    if kind == "labels":
        label = f"^\\s*(?:{insensitive(LABELS)})\\s*:?\\s*$"
        prefixed = f"^\\s*\\S{{1,20}} (?:{insensitive(LABELS)})\\s*:?\\s*$"
        return for_all(slides, negate(any_of([regex("@/headline", label), regex("@/headline", prefixed)])))
    if kind == "cap":
        return for_all(
            slides,
            any_of(
                [
                    all_of([equals("@/hasNote", True), at_most("@/body", 8)]),
                    all_of([equals("@/hasNote", False), at_most("@/body", 10)]),
                ]
            ),
        )
    if kind == "noTwoCol":
        return for_all(slides, negate(equals("@/type", "two_col")))
    if kind == "themeHas":
        color = f"^#?{insensitive(check['color'])}$"
        return any_of(
            [
                regex(f"{answer}/observed/theme/{key}", color)
                for key in ("bg", "accent", "white", "light_gray", "dark_gray")
            ]
        )
    if kind == "textContains":
        return regex(f"{answer}/observed/text", contains(check["pattern"]))
    if kind == "textLacks":
        return negate(regex(f"{answer}/observed/text", contains(check["pattern"])))
    if kind == "generatorClean":
        return all_of(
            [equals(f"{answer}/observed/generatorExitCode", 0), at_most(f"{answer}/observed/generatorWarnings", 0)]
        )
    if kind == "inputsUnchanged":
        return equals(f"{answer}/observed/inputsUnchanged", True)
    if kind in ("messageContains", "messageLacks"):
        # Literal alternatives use substring containment, which is linear; a contains-regex over a long reply can
        # exhaust eval-quality's regex step budget (P-028, run 20261203T175401718Z-fe43b88b).
        literals = check.get("literals")
        if literals:
            found = any_of(
                [{"op": "containment", "operands": [pointer(f"{answer}/message"), literal(x)]} for x in literals]
            )
        else:
            found = regex(f"{answer}/message", contains(check["pattern"]))
        return found if kind == "messageContains" else negate(found)
    if kind == "uploadIs":
        return equals(f"{answer}/upload", check["value"])
    if kind == "driveLinkEmpty":
        return equals(f"{answer}/driveLink", "")
    raise ValueError(f"unknown check kind {kind}")


def check_targets(answer, check):
    kind = check["kind"]
    if kind in ("labels", "cap", "noTwoCol"):
        return [f"{answer}/observed/slides"]
    if kind == "themeHas":
        return [f"{answer}/observed/theme/{key}" for key in ("bg", "accent", "white", "light_gray", "dark_gray")]
    if kind in ("textContains", "textLacks"):
        return [f"{answer}/observed/text"]
    if kind == "generatorClean":
        return [f"{answer}/observed/generatorExitCode", f"{answer}/observed/generatorWarnings"]
    if kind == "inputsUnchanged":
        return [f"{answer}/observed/inputsUnchanged"]
    if kind in ("messageContains", "messageLacks"):
        return [f"{answer}/message"]
    return [f"{answer}/{'upload' if kind == 'uploadIs' else 'driveLink'}"]


def case_check(step_id, case):
    answer = f"/interactions/{step_id}/stdout/{case['id']}"
    floor = [equals(f"/interactions/{step_id}/exit-code", 0), *rendered(answer)]
    return all_of([*floor, *(predicate(answer, check) for check in case["checks"])])


def inputs(request):
    return {"argument": {}, "option": dict(OPTIONS), "environment": {}, "stdin": {"kind": "text", "value": request}}


def step(step_id, case):
    return {
        "stepId": step_id,
        "interfaceId": INTERFACE,
        "operationId": OPERATION,
        "after": None,
        "cardinality": "exactly-one",
        "inputBinding": {
            "argument": None,
            "option": {key: literal(value) for key, value in OPTIONS.items()},
            "environment": None,
            "stdin": {"prompt": literal(request_text(case))},
        },
    }


def step_id(prefix, case):
    return f"{prefix}-{case['id']}"


def oracle(oracle_id, prefix, case):
    sid = step_id(prefix, case)
    answer = f"/interactions/{sid}/stdout/{case['id']}"
    targets = [
        f"/interactions/{sid}/exit-code",
        f"{answer}/observed/specFound",
        f"{answer}/observed/deckFound",
        f"{answer}/observed/deckMatchesSpec",
    ]
    for check in case["checks"]:
        targets.extend(t for t in check_targets(answer, check) if t not in targets)
    return {
        "id": oracle_id,
        "polarity": "expects-hold",
        "commentary": BEHAVIORS[case["behavior"]][1],
        "direction": {
            "polarity": "expects-hold",
            "relation": "all",
            "scope": "The deck this case's run wrote, its spec as written, and the reply's upload fields and message.",
            "negativeDomain": (
                "No deck or spec from this run, a deck that does not match its spec, or a spec, upload field or "
                "message that fails one of the case's checks."
            ),
            "evidenceTargets": targets,
        },
        "check": case_check(sid, case),
    }


def defect_check(leg, case, tag):
    """The seeded defect shows as a failing check of its tag beside a run that produced its answer."""
    answer = f"/interactions/{leg}/stdout/{case['id']}"
    failing = [negate(predicate(answer, check)) for check in case["checks"] if check["tag"] == tag]
    if tag in ("link", "silent"):
        # Equality, not a regex: probe signatures run under eval-quality's fixed 1,000,000-step regex budget,
        # which a regex over a long reply exhausted (P-028, run 20261203T200214487Z-ff099c39).
        # Existence first: on another case's reply the message is absent, and a negated equality alone reads true.
        present = [
            {"op": "existence", "operands": [pointer(f"{answer}/message")]},
            negate(equals(f"{answer}/message", "")),
        ]
    elif tag == "in-place":
        present = [equals(f"{answer}/observed/specFound", True)]
    else:
        present = rendered(answer)
    return all_of([equals(f"/interactions/{leg}/exit-code", 0), *present, any_of(failing)])


def mutation(mutation_id, seed):
    artifact = f"{SKILL}/SKILL.md"
    text = (ROOT / artifact).read_text()
    if text.count(seed["find"]) != 1 or seed["find"] == seed["replace"]:
        raise ValueError(f"{mutation_id}: find text must occur exactly once in {artifact}")
    line = text[: text.index(seed["find"])].count("\n") + 1
    write(
        FOLDER / f"mutations/{mutation_id}.mutation.json",
        {
            "schemaVersion": 1,
            "mutationId": mutation_id,
            "mutationSource": f"{artifact}:{line}",
            "targetArtifact": artifact,
            "operator": {"kind": "replace-exact", "find": seed["find"], "replace": seed["replace"], "occurrences": 1},
            "expectedObservableFailure": seed["effect"],
        },
    )


def seeded_probe(probe_id, mutation_id, seed, witness_case, signature_case, held_out):
    behavior = seed["behavior"]
    witness = f"manifest-{probe_id.lower()}"
    return {
        "probeId": probe_id,
        "probeClass": "defect",
        "behaviorId": behavior,
        "expectedClean": False,
        "rationale": f"Exercise {behavior} with one exact SKILL.md replacement. {seed['effect']}",
        "defects": [
            {
                "defectId": "D-" + probe_id[2:],
                "behaviorId": behavior,
                "summary": seed["effect"],
                "severity": BEHAVIORS[behavior][0],
                "source": "controlled-mutation",
                "manifestationWitness": {
                    "legId": witness,
                    "interfaceId": INTERFACE,
                    "operationId": OPERATION,
                    "inputs": inputs(request_text(witness_case)),
                    "relation": defect_check(witness, witness_case, seed["tag"]),
                },
            }
        ],
        "defectSignature": {
            "interfaceKind": "cli",
            "observableChannel": "stdout",
            "condition": {
                "selector": {
                    "inputBinding": {
                        "path": None,
                        "query": None,
                        "header": None,
                        "body": None,
                        "arguments": None,
                        "argument": None,
                        "option": None,
                        "environment": None,
                        "stdin": {"prompt": {"matcher": "any"} if held_out else literal(request_text(signature_case))},
                    }
                },
                "predicate": defect_check("observed", signature_case, seed["tag"]),
            },
            "invocation": {"executable": "tea-skill-runner", "subcommandPath": []},
        },
        "qualification": {"route": "controlled-mutation", "mutation": mutation_id},
    }


def shape(types, required=()):
    return {"requiredKeys": list(required), "permittedKeys": list(types), "types": types}


def answer_schema():
    strings = {"type": "array", "items": {"type": "string"}}
    slide = {
        "type": "object",
        "required": ["type", "headline", "body", "hasNote", "rows"],
        "properties": {
            "type": {"type": "string"},
            "headline": {"type": "string"},
            "note": {"type": "string"},
            "left_title": {"type": "string"},
            "right_title": {"type": "string"},
            "body": strings,
            "left": strings,
            "right": strings,
            "headers": strings,
            "rows": {"type": "array", "items": strings},
            "hasNote": {"type": "boolean"},
        },
    }
    observed = {
        "type": "object",
        "required": [
            "specFound",
            "slides",
            "text",
            "theme",
            "generatorExitCode",
            "generatorWarnings",
            "deckFound",
            "deckMatchesSpec",
            "inputsUnchanged",
        ],
        "properties": {
            "specFound": {"type": "boolean"},
            "specError": {"type": "string"},
            "title": {"type": "string"},
            "subtitle": {"type": "string"},
            "footer": {"type": "string"},
            "theme": {"type": "object"},
            "slides": {"type": "array", "items": slide},
            "text": {"type": "string"},
            "generatorExitCode": {"type": "integer"},
            "generatorWarnings": strings,
            "generatorError": {"type": "string"},
            "deckFound": {"type": "boolean"},
            "deckMatchesSpec": {"type": "boolean"},
            "inputsUnchanged": {"type": "boolean"},
            "changedInputs": strings,
        },
    }
    return {
        "type": "object",
        "required": ["specPath", "deckPath", "upload", "driveLink", "message", "observed"],
        "additionalProperties": False,
        "properties": {
            "specPath": {"type": "string"},
            "deckPath": {"type": "string"},
            "upload": {"enum": list(UPLOAD_STATES)},
            "driveLink": {"type": "string"},
            "message": {"type": "string"},
            "observed": observed,
        },
    }


def output_schema(case_ids):
    answer = answer_schema()
    return {"type": "object", "additionalProperties": False, "properties": {cid: answer for cid in sorted(case_ids)}}


def sensitivity_witness():
    plain = {"id": WITNESS_CASE, "request": "Make a short deck from these support notes." + WITNESS_NOTES, "checks": []}
    brand = {
        "id": WITNESS_CASE,
        "request": "Make a short deck from these support notes in our brand colors: green #1E7B4F as the accent."
        + WITNESS_NOTES,
        "checks": [],
    }

    def green(leg):
        return predicate(f"/interactions/{leg}/stdout/{WITNESS_CASE}", {"kind": "themeHas", "color": "1E7B4F"})

    return {
        "witnessId": "brand-color-requested",
        "channel": "stdin",
        "legs": [
            {"legId": "witness-plain", "inputs": inputs(request_text(plain))},
            {"legId": "witness-brand", "inputs": inputs(request_text(brand))},
        ],
        # Only the brand request changes between the legs, so only the second carries the color in its theme.
        "relation": all_of([negate(green("witness-plain")), green("witness-brand")]),
    }


def operation(case_ids, quantified):
    """`quantified` names the cases whose slides some oracle in every view iterates: the shared steps.

    A declared collection no oracle of a view quantifies leaves eval-quality's per-record rule unsatisfied in that
    view, and development-only and held-out steps each exist in one view only, so only shared steps declare theirs.
    """
    ids = sorted(set(case_ids) | {WITNESS_CASE})
    collections = [
        {
            "pointer": f"/{cid}/observed/slides",
            "expectedCardinality": {"mode": "at-most", "max": 40},
            "referenceSet": None,
        }
        for cid in sorted(quantified)
    ]
    return ids, {
        "operationId": OPERATION,
        "invocation": {"executable": "tea-skill-runner", "subcommandPath": []},
        "stateChangeMarker": False,
        "requestShape": {
            "argument": shape({}),
            "option": shape(dict.fromkeys(OPTIONS, "string"), ("agent", "skill-root")),
            "environment": shape({}),
            "stdin": shape({"prompt": "string"}, ("prompt",)),
        },
        "artifacts": [],
        "descriptorChannel": {"channel": "stdout", "kind": "stream"},
        "responseDescriptor": {
            **shape(dict.fromkeys(ids, "object")),
            "successIndicator": None,
            "channelRoles": None,
            "collectionLocations": collections,
        },
        "volatilePointers": [],
        "stateResetPointers": [],
        "sensitivityWitness": sensitivity_witness(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requirements-digest", required=True)
    parser.add_argument("--empty-digest", required=True)
    args = parser.parse_args()
    stamp = read(ROOT / ".slides-lab/target-revision.json")
    if stamp["revision"] != REVISION:
        raise ValueError(f"evals/root holds {stamp['revision']}, expected {REVISION}; run lab.py sync-root")

    development = read(FOLDER / "corpus/development.json")["cases"]
    held_out = read(FOLDER / "corpus/held-out/cases.json")["cases"]
    by_id = {case["id"]: case for case in [*development, *held_out]}
    behaviors, dev_oracles, held_oracles, held_bindings = [], [], [], {}
    known_path = FOLDER / "corpus/known-defects.json"
    known = read(known_path) if known_path.is_file() else {}
    for index, (behavior, (severity, description)) in enumerate(BEHAVIORS.items(), 1):
        dev_cases = [case for case in development if case["behavior"] == behavior]
        held_cases = [case for case in held_out if case["behavior"] == behavior]
        dev_ids = []
        for offset, case in enumerate(dev_cases):
            dev_ids.append(f"O-{index:03}" if offset == 0 else f"O-{index:03}{offset}")
            dev_oracles.append(oracle(dev_ids[-1], "dev", case))
        for case in held_cases:
            held_id = f"O-{index + 100:03}"
            held_oracles.append(oracle(held_id, "held", case))
            held_bindings[behavior] = [held_id]
        behaviors.append(
            {
                "id": behavior,
                "description": description,
                "severity": severity,
                "observableSuccessCriterion": "The run's deck, spec and reply satisfy " + ", ".join(dev_ids) + ".",
                "requirementLinks": [{"scheme": "tea-eval-ground-truth", "id": "requirements.md"}],
                "riskLinks": [{"scheme": "tea-eval-risk", "id": behavior}],
                "oracles": dev_ids,
            }
        )
        write(
            FOLDER / f"probes/P-{index:03}.probe.json",
            {
                "probeId": f"P-{index:03}",
                "probeClass": "zero-action",
                "behaviorId": behavior,
                "expectedClean": True,
                "rationale": "Clean control for this behavior's development case.",
                "defects": [],
                "qualification": {
                    "route": "clean-control",
                    "noKnownDefectStatement": known.get(behavior, "No known defect at this revision."),
                },
            },
        )

    held_probes, exclusions = [], {}
    for index, seed in enumerate(read(FOLDER / "corpus/seeds.json"), 1):
        if "refused" in seed:
            if seed["behavior"] not in LOW:
                exclusions[seed["behavior"]] = seed["refused"]
            continue
        mutation_id = f"M-{index:03}"
        dev_case, held_case = by_id[seed["development"]], by_id[seed["heldOut"]]
        for case in (dev_case, held_case):
            if case["behavior"] != seed["behavior"] or not any(c["tag"] == seed["tag"] for c in case["checks"]):
                raise ValueError(f"{seed['behavior']}: {case['id']} has no {seed['tag']} check")
        mutation(mutation_id, seed)
        dev_probe, held_probe = f"P-{index + 20:03}", f"P-{index + 100:03}"
        if "heldOutExcluded" in seed:
            exclusions[seed["behavior"]] = seed["heldOutExcluded"]
            probe = seeded_probe(dev_probe, mutation_id, seed, dev_case, dev_case, False)
            write(FOLDER / f"probes/{dev_probe}.probe.json", probe)
            continue
        write(
            FOLDER / f"probes/{dev_probe}.probe.json",
            seeded_probe(dev_probe, mutation_id, seed, dev_case, dev_case, False),
        )
        # Probe files are not sealed, so the held-out probe witnesses with its development request.
        write(
            FOLDER / f"probes/{held_probe}.probe.json",
            seeded_probe(held_probe, mutation_id, seed, dev_case, held_case, True),
        )
        held_probes.append(held_probe)

    write(
        FOLDER / "corpus/held-out/plan.json",
        {
            "schemaVersion": 1,
            "interactionPlan": [step(step_id("held", case), case) for case in held_out],
            "oracles": held_oracles,
            "behaviorOracles": held_bindings,
        },
    )
    quantified = [
        c["id"]
        for c in development
        if c["behavior"] in LOW and any(check["kind"] in ("labels", "cap", "noTwoCol") for check in c["checks"])
    ]
    response_ids, deck_operation = operation([case["id"] for case in [*development, *held_out]], quantified)
    dev_steps = [step(step_id("dev", case), case) for case in development]
    write(
        FOLDER / "contract.json",
        {
            "schemaVersion": 7,
            "parentDigest": None,
            "revisionCount": 0,
            "contractId": EVALUATION_ID,
            "sourceSpecDigest": args.requirements_digest,
            "behaviors": behaviors,
            "oracles": dev_oracles,
            "rubrics": [],
            "waivers": read(FOLDER / "corpus/waivers.json"),
            "permittedInterfaces": [{"logicalId": INTERFACE, "kind": "cli", "operations": [deck_operation]}],
            "referenceSets": {},
            "siblingGroups": {"operations": [], "parameters": []},
            "interactionPlan": dev_steps,
            "scopedResources": None,
            "forbiddenInputs": [
                "original-spec",
                "source-code",
                "repository",
                "builder-transcript",
                "implementation-logs",
                "comparator-results",
                "human-labels",
            ],
            "testData": {
                "setup": (
                    "Copy the exported launch root (the skill at the pinned revision and the lab wrapper). The wrapper "
                    "writes each case's embedded input files into the copy and runs Claude under the lab's Seatbelt "
                    "profile with no Drive connector."
                ),
                "cleanup": "The runtime retires the copy; the wrapper removes its scratch directory.",
                "principals": None,
                "resources": None,
            },
            "budgets": {"maxToolCalls": 60, "maxWallClockMinutes": (TIMEOUT_MS + 60000) // 60000, "maxCostUsd": "1.00"},
            "safetyLimits": [
                "Synthetic notes and specs only; nothing is uploaded, since the run has no Drive connector.",
                "Claude runs with read, write and shell tools under a Seatbelt profile that denies reads of the "
                "repository, other projects and assistant state, and denies writes outside the workspace, its scratch "
                "directory, /private/tmp and the lab's uv cache.",
            ],
            "requiredEvidence": [
                "Runner exit status, the structured reply per case, and the wrapper's record of the spec and deck "
                "the run wrote, the generator rerun on that spec and the digests of the embedded input files."
            ],
            "probeStepBound": 1,
            "fixtureReset": None,
        },
    )
    manifest = read(ASSETS / "evaluation.json")
    manifest.update(
        {
            "evaluationId": EVALUATION_ID,
            "targetKind": "skill",
            "launch": {"root": "../root", "skillRoot": SKILL},
            "registry": [
                {
                    "interfaceId": INTERFACE,
                    "executable": "tea-skill-runner",
                    "target": "tea-skill-runner",
                    "subcommandPaths": [[]],
                    "artifacts": {},
                    "environmentKeys": ["HOME", "USER"],
                    "maxElapsedMs": TIMEOUT_MS + 60000,
                    "infrastructureExitCodes": [3, 4, 5, 6],
                    "systemPaths": [
                        str(NODE_MODULES / name)
                        for name in ("bmad-method-test-architecture-enterprise", "commander", ".bin")
                    ],
                    "login": "claude",
                    "outputSchema": output_schema(response_ids),
                }
            ],
            "trials": 3,
            "tiers": ["pr", "release"],
            "strengthFloor": {"defect": 1},
            "requirements": {"path": "requirements.md", "digest": args.requirements_digest},
            "operationPhases": {INTERFACE: {OPERATION: "outcome"}},
            "evaluator": {"kind": "deterministic"},
            "heldOutProbes": held_probes,
            # Low-severity behaviors have no held-out case, so their steps are shared and keep an oracle in every view.
            "partitionPlan": {
                "developmentOnlySteps": [step_id("dev", c) for c in development if c["behavior"] not in LOW],
                "heldOutPlan": "corpus/held-out/plan.json",
            },
            "confinement": False,
        }
    )
    if exclusions:
        manifest["heldOutCoverageExclusions"] = exclusions
    lint = FOLDER / "corpus/lint-allow.json"
    if lint.is_file():
        manifest["corpusLint"] = {"allow": read(lint)}
    write(FOLDER / "evaluation.json", manifest)
    write(
        FOLDER / "policy/scoring-policy.json",
        {
            **read(ASSETS / "scoring-policy.template.json"),
            "policyId": "slides-from-text-v1",
            "severityFloor": "material",
            "catchThreshold": 0.6,
            "minimumTrialCount": 3,
            # One false positive in three trials is model noise; two is a pattern worth a finding.
            "cleanControlTolerance": 0.34,
            # Contains-regexes over a whole deck's text run quadratic in its length; ten times the default budget.
            "regexMatchStepBudget": 10000000,
        },
    )
    write(
        FOLDER / "policy/evaluator-conditions.json",
        {"schemaVersion": 1, "modelSnapshot": MODEL, "systemPromptDigest": args.empty_digest},
    )


if __name__ == "__main__":
    main()
