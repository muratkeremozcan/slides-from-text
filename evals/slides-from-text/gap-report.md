# Gap report: slides-from-text skill

## Evaluation brief

- **What was tested:** the `slides-from-text` skill, run by Claude Sonnet (`claude-sonnet-5-5`) through `tea-skill-runner` on raw notes and user specs with no Google Drive connector. The oracles read the spec and deck each run actually wrote, a generator rerun on that spec, and the digests of the user's input files. Nine behaviors: statement headlines (B-001), line and row caps (B-002), `two_col` only for contrast (B-003), distilled over raw source (B-004), no deck reported over a generator warning (B-005), the user's spec left untouched (B-006), brand theme (B-007), the no-Drive report (B-008), source fidelity (B-011).
- **Verdict (development, committed `898cfef`, the accepted baseline):** run `20261203T182321988Z-cfe8d5fb`, score `20261203T184107931Z-7266ff0f`, exit 0, `dirty: false`. All nine clean controls held in 3 of 3 trials; all seven seeded defects caught 3 of 3; defect class eligible 7, caught 7, rate 1, floor 1 `meets`. Each seeded probe's contract verdict reads CONCERNS for three discipline rules the contract leaves uncovered (G-006).
- **Verdict (held-out, after the fix):** run `20261203T173402419Z-ccdb727f`, score `20261203T174158667Z-7dee2527`, exit 0. Six of seven seeded defects caught 3 of 3; P-109 (B-011) caught 1 of 3; defect class rate 0.857 against floor 1, `does-not-meet` (`rate-below-floor`).
- **What it means:** the skill now does what its requirements say on every development case. One real defect was found and fixed: without a fidelity rule the agent invented next-step lines in every trial. On the unseen held-out notes, removing that rule again produced invented lines only once in three trials, so the held-out evidence for B-011's guard is weak.
- **Limits:** three trials per arm (the policy minimum); TEA confinement off, replaced by the lab's Seatbelt profile; the last scored held-out run predates the current held-out B-011 case, whose seed did not manifest in its one qualification attempt (G-005, open); Drive upload itself (B-009, B-010) is out of scope.
- **Next step:** a follow-up PR for G-005 and G-006; the release tier's held-out check fails until G-005 closes.
- **Links:** `evals/slides-from-text/runs/20261203T170529481Z-b7f4673c`, `evals/slides-from-text/runs/20261203T173402419Z-ccdb727f/gap-view.json`, `evals/slides-from-text/ci/evaluation-ci-plan.json`, `evals/slides-from-text/target-findings.json`.

## What the target got wrong

- **T-001:** SKILL.md stated the body-line budget two ways ("5-10 lines max per slide" and "Max 10 body lines; 8 with a note").
- **T-002:** it never said whether `""` spacer lines count toward the cap; the script counts them.
- **T-003:** it asked for headlines under ~90 characters while the generator warns only past 120, so 91 to 119 passed the Step 2 gate.
- **T-004:** it had no rule that slides stay faithful to the source text.
- **T-005:** it never said what to report when the Drive tool is absent.
- **T-006:** `two_col` columns had no stated cap.
- **T-007:** with no fidelity rule, the agent added "Next: ..." lines the notes never gave in 3 of 3 clean trials (P-009).

## Improvement opportunities

| Finding | Source | Evidence | Target artifact | Proposed change | Disposition |
| --- | --- | --- | --- | --- | --- |
| T-001 | authoring | `authoring-log.md` AF-1 | `skills/slides-from-text/SKILL.md` | State the line caps once, in Step 1 | this PR |
| T-002 | authoring | `authoring-log.md` AF-2 | `skills/slides-from-text/SKILL.md` | Count spacer lines toward the cap | this PR |
| T-003 | authoring | `authoring-log.md` AF-3 | `skills/slides-from-text/SKILL.md` | One headline limit, 90, that the agent checks | this PR |
| T-004 | authoring (B-011) | `authoring-log.md` AF-4 | `skills/slides-from-text/SKILL.md` | Add a source-fidelity rule | this PR |
| T-005 | authoring (B-008) | `authoring-log.md` AF-5 | `skills/slides-from-text/SKILL.md` | Report the no-Drive case as a failed upload | this PR |
| T-006 | authoring | `authoring-log.md` AF-6 | `skills/slides-from-text/SKILL.md` | Give each `two_col` column the same cap | this PR |
| T-007 | clean-control failure (B-011, material) | run `20261203T162719298Z-8bb87f43`, score `20261203T164350137Z-74b31af1`, P-009 trials 1 to 3 | `skills/slides-from-text/SKILL.md` | The fidelity rule of T-004 | this PR |

## Net improvements

- **T-004, T-007:** P-009 votes `false-positive, false-positive, false-positive` in score `20261203T164350137Z-74b31af1`, then `passed-clean-control` 3 of 3 in score `20261203T184107931Z-7266ff0f` (the accepted baseline).
- **T-001, T-002, T-006:** P-002 `passed-clean-control` 3 of 3 before and after; P-022 caught 3 of 3 before and after.
- **T-003:** P-001 `passed-clean-control` 3 of 3 before and after; P-025 caught 3 of 3 before and after.
- **T-005:** P-008 `passed-clean-control` 3 of 3 before and after; P-028 caught 3 of 3 before and after; held-out P-108 caught 3 of 3 before and after.
- **Development strength:** defect class caught 6 of 6 before (before state), 7 of 7 after, the seventh being the B-011 seed the fix made possible.

## Gaps

### G-001: B-002 seed did not manifest (closed)

- **Failed check:** P-022 mutated arm held (exit 11, run `20261203T160145253Z-5e3a1fa4`), then `seeded-fault-fired` (run `20261203T160350775Z-a2dc29d7`) and again (run `20261203T162344875Z-05dc7239`).
- **Cause:** thirteen distinct findings split by "one slide, one point" with or without the cap; SKILL.md restates the cap in a second place.
- **Repair:** single-idea list cases with "keep it on one slide if it fits", so the cap alone decides.
- **After:** P-022 caught 3 of 3 (development), P-102 caught 3 of 3 (held-out).

### G-002: B-005 seed masked (closed)

- **Failed check:** P-025 mutated arm held (runs `20261203T161853806Z-e801d32a` and `20261203T165844177Z-e2be71f9`).
- **Cause:** Sonnet fixed line-count and headline warnings through Step 1's own caps, which the T-001 and T-003 fixes made explicit.
- **Repair:** cases whose warning is rendered height, which no Step 1 rule names, verified against the generator.
- **After:** P-025 caught 3 of 3, P-105 caught 3 of 3.

### G-003: B-011 oracle too weak (closed)

- **Failed check:** P-029 mutated arm held (run `20261203T161853806Z-e801d32a`); told to add figures, Sonnet added none.
- **Cause:** the digit-only oracle missed the invented "Next: ..." lines both arms produced.
- **Repair:** the B-011 check also fails next-step, action-item, recommendation and owner lines; the seed waited for the fidelity rule.
- **After:** P-009 held 3 of 3, P-029 caught 3 of 3.

### G-004: held-out B-006 case unscoreable (closed)

- **Failed check:** P-106 no evidence artifact, O-106 infrastructure-error (score `20261203T165543851Z-d974239b`).
- **Cause:** the case's only fix needed an invented figure; the agent rightly refused and wrote no deck.
- **Repair:** a spec with a mechanical fix. The engine's finding quoted the old case, so its text is retired.
- **After:** P-106 caught 3 of 3.

### G-005: held-out B-011 seed manifests intermittently (open, follow-up PR)

- **Outcome:** P-109 caught 1 of 3 (`confirmed, confirmed, caught`), score `20261203T174158667Z-7dee2527`; defect class `does-not-meet` at floor 1. Murat kept floor 1 and the case was replaced (support-team retro notes); in run `20261203T184117180Z-2ce8ab75` (`dirty: false`) its mutated arm held again, exit 11. One manifestation in four attempts across two held-out cases.
- **Cause (from development, held-out content closed):** without the fidelity rule Sonnet stays faithful on most notes, so the seed mostly measures the model's own behavior; development P-029 caught 3 of 3 in every run.
- **Decision (Murat, 2026-12-03):** accept the development baseline and leave this open for a follow-up PR: find held-out notes that reliably draw invented lines without the rule, or exclude B-011 from the held-out partition as vendor-owned. Until then the release tier's held-out check fails.

### G-006: discipline coverage gaps (open, follow-up PR)

- **Outcome:** every seeded probe's evidence artifact reads contract verdict CONCERNS, with `coverageGaps` for `success-indicator-separation`, `malformed-input` and `per-record` unsatisfied and no waiver (score `20261203T184107931Z-7266ff0f`); `ci --tier pr` passes with replay warnings.
- **Repair:** add a malformed-input step (for example a non-JSON user spec), separate the reply's success indicator from its evidence, and a per-record oracle for the multi-slide outputs, or waive each with a reason.

## Held-out results

| Probe | Class | Outcome (after) |
| --- | --- | --- |
| P-101 | defect | caught 3/3 |
| P-102 | defect | caught 3/3 |
| P-104 | defect | caught 3/3 |
| P-105 | defect | caught 3/3 |
| P-106 | defect | caught 3/3 |
| P-108 | defect | caught 3/3 |
| P-109 | defect | not caught, 1/3 |

Held-out independence: three held-out cases changed during the loop (B-002 twice before any held-out run, B-005 and B-006 after the first held-out run), each for an instrument reason recorded in `authoring-log.md`. The current held-out run describes the committed held-out material (`check` prints no `held-out-drift`).
