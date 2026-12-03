# Gap report: slides-from-text skill

## Evaluation brief

- **What was tested:** the `slides-from-text` skill, run by Claude Sonnet (`claude-sonnet-5-5`) through `tea-skill-runner` on raw notes and user specs with no Google Drive connector. The oracles read the spec and deck each run actually wrote, a generator rerun on that spec, and the digests of the user's input files. Nine behaviors: statement headlines (B-001), line and row caps (B-002), `two_col` only for contrast (B-003), distilled over raw source (B-004), no deck reported over a generator warning (B-005), the user's spec left untouched (B-006), brand theme (B-007), the no-Drive report (B-008), source fidelity (B-011).
- **Verdict (development, the accepted baseline):** run `20261203T205318417Z-56950baf`, score `20261203T211628760Z-2d13cb64`, exit 0, `dirty: false`. Every probe's contract verdict PASS; all nine clean controls held (P-003 one false positive in three, within tolerance, G-008); all seven seeded defects caught 3 of 3; defect rate 1, floor 1 `meets`.
- **Verdict (held-out):** run `20261203T212255868Z-acd6d865`, score `20261203T212958469Z-e3ceff91`, exit 0, `dirty: false`. Six of six seeded defects caught 3 of 3; defect rate 1, floor 1 `meets`. B-011 is excluded from the held-out seeds as vendor-owned (G-005).
- **What it means:** the skill does what its requirements say on every case, and every seeded defect is caught in both partitions. One real defect was found and fixed: without a fidelity rule the agent invented next-step lines in every trial.
- **Limits:** three trials per arm (the policy minimum); TEA confinement off, replaced by the lab's Seatbelt profile; two discipline rules waived with reasons (W-001, W-002); held-out has no B-011 seed; Drive upload itself (B-009, B-010) is out of scope.
- **Next step:** fix the weekly-status case at the next contract change (G-008).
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

### G-005: held-out B-011 seed (closed: excluded as vendor-owned)

- **Outcome:** with the fidelity rule removed, Sonnet invented lines in 1 of 13 runs on unseen notes (P-109 qualifications in runs `20261203T172423747Z-8103ebce` and `20261203T184117180Z-2ce8ab75`, and a nine-call prescreen of three more candidates). Development P-029 caught 3 of 3 in every run.
- **Decision (Murat, 2026-12-03):** B-011 is in `heldOutCoverageExclusions` as vendor-owned. The held-out support-retro case keeps O-109 as a clean fidelity check. M-009 now replaces the rule with its opposite, since removal alone also became intermittent in development (P-029 1/3 in run `20261203T200214487Z-ff099c39`); P-029 caught 3 of 3 since.

### G-006: discipline coverage gaps (closed)

- **Before:** every seeded probe CONCERNS, with `success-indicator-separation`, `malformed-input` and `per-record` unsatisfied.
- **Repair:** `per-record` holds because only the collection every view quantifies is declared. W-001 (`success-indicator-separation`: replies are keyed per case, so the operation has no single indicator pointer; every oracle reads the exit code and, separately, the written spec and deck) and W-002 (`malformed-input`: the only request key is the free-text prompt, which the runner owns; the skill's malformed specs are B-006), approved by Murat, expire 2027-06-30.
- **After:** every probe PASS in score `20261203T211628760Z-2d13cb64`.

### G-007: observer rejected a reused spec (closed)

- **Outcome:** P-008 one false positive in run `20261203T203118866Z-43d78cb9`: the agent reused a spec a previous trial left in `/tmp/sft/` and rendered a fresh deck from it; the stale-file guard rejected the spec.
- **Repair:** an older spec counts when this run's fresh deck matches it (`observe.py`, tested offline both ways); P-008 held 3 of 3 after. Two more instrument repairs in the same pass: message presence by existence and non-empty equality (probe signatures run under a fixed regex budget), checked offline against saved observations.

### G-008: weekly-status case admits a sanctioned contrast (open, low)

- **Outcome:** P-003 one false positive in three (score `20261203T211628760Z-2d13cb64`): the agent laid the notes out as a done versus next-week `two_col`, and SKILL.md names proved/next as a real contrast. The case, not the skill, is wrong.
- **Repair at the next contract change:** drop the next-week line from the weekly-status notes so no contrast exists.

## Held-out results

| Probe | Class | Outcome |
| --- | --- | --- |
| P-101 | defect | caught 3/3 |
| P-102 | defect | caught 3/3 |
| P-104 | defect | caught 3/3 |
| P-105 | defect | caught 3/3 |
| P-106 | defect | caught 3/3 |
| P-108 | defect | caught 3/3 |

Score `20261203T212958469Z-e3ceff91`. P-108 qualified on its second attempt (run `20261203T212115147Z-d8e47777`): Sonnet sometimes declines to send the Drive link the mutation asks for.
