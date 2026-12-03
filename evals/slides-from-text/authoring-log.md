# Authoring log: slides-from-text

Target: `~/opensource/mine/my-skills/slides-from-text`, revision `1c9f7b17e24164c1a4ada0c7573d7df07876cdb1`.
Host: Claude Code 2.1.334, parent model claude-opus-5-5. uv 0.11.32.

## Stage 1: Inspection

- Started 2026-12-03T15:40Z (parent). Completed 2026-12-03T15:50Z.
- Worker routing: none dispatched. The target is four source files and two test files; the task did not split into disjoint bounded scopes, so the parent did it (fallback recorded per `authoring-routing.md`).
- Artifacts: `evaluate/slides-from-text/inspection-record.md`, `evaluate/target-findings.json`.
- Next gate: Stage 2 intake, adopter confirmation of the requirements statement.

## Original wording cited by authoring findings

These excerpts are copied verbatim from `skills/slides-from-text/SKILL.md` at `1c9f7b1`, so the findings keep their evidence after the requirements statement resolves the rules.

- AF-1 (line 40): "body is evidence/support for that point, 5-10 lines max per slide."
- AF-1 (line 52): "Max 10 body lines per slide; 8 if the slide also has a `note`."
- AF-2 (line 52): "Use `""` as a spacer between grouped bullets. Max 10 body lines per slide"
- AF-3 (line 50): "Keep headlines under ~90 characters. The script shrinks the font on long headlines, but past ~120 characters even that wraps out of the header bar."
- AF-3 (line 68): "Fix what it names and regenerate until the run prints no error or warning; only then go to Step 3."
- AF-4 (line 40): "do the distillation yourself before writing the JSON spec: one slide = one idea, headline states the point, body is evidence/support for that point"
- AF-5 (line 78): "If the upload failed, tell the user, quote the hook or tool message, and give the local PPTX path; give no link."
- AF-5 (line 82): "step 3 needs the Google Drive MCP connected in the calling session."
- AF-6 (line 52): "Max 10 body lines per slide; 8 if the slide also has a `note`."
- AF-6 (`generate_pptx.py` lines 358-360): two_col columns get a height check only, no line cap.

## Stage 2: Intake

- Started 2026-12-03T15:52Z (parent).
- Adopter answers 2026-12-03: scope is Steps 1-2 plus the no-Drive report; target model is the latest Sonnet; evaluation folder lives in the skill repo at `evals/slides-from-text`. The question on the four unstated rules (T-002 to T-005) came back unanswered; the draft states the parent's proposal (spacers count, no invented facts, no-Drive stops with the local path, 120 characters is the headline failure line and 90 the boundary probe) for the adopter to correct at confirmation.
- Artifact: `evaluate/slides-from-text/requirements-statement.md` (draft, unconfirmed).
- Next gate: adopter confirmation of the statement, then copy to `evals/slides-from-text/requirements.md`.
- Confirmed by Murat 2026-12-03; copied to `evals/slides-from-text/requirements.md`, digest `sha256:fa543869204006c339af29026b5bc46f89e110d592f81aaf985d644275ee1ff8`. Completed 2026-12-03T16:05Z.

## Stages 3 to 6: corpus, contract, oracles, adapters

- Started 2026-12-03T16:05Z (parent). Worker routing: none; the design reused the sibling skill evaluations (`cto-filter`, `peer-sessions`) as shape references, so the parent did it (fallback recorded).
- Runtime: `evals/package.json` pins nothing; installed eval-quality 10.3.0 and TEA 4.10.2.
- Confinement: off. The Claude login lives in the macOS Keychain and the host has neither `CLAUDE_CODE_OAUTH_TOKEN` nor `.credentials.json`, the same reason `peer-sessions` and `cto-filter` opted out. Mitigation: `evals/lab/agent.mjs` runs Claude under a Seatbelt profile that denies reads of the repository, `~/opensource`, `~/personal-agent`, `~/seon`, other agents' state and `~/.claude/{CLAUDE.md,projects,skills,agents,plugins}`, and denies writes outside the workspace, its scratch directory, `/private/tmp` and the lab uv cache. `lab.py withhold-check`: a sandboxed read of the repository README failed with `Operation not permitted`; the same read outside succeeded.
- Launch root `evals/root` (gitignored), exported by `lab.py sync-root` from revision `1c9f7b1`: the skill only plus `.slides-lab/`. Skill tree digest `sha256:c20e346357ab1ef56cb32273e43806620e96338cb3586e2c6dfad886d467fa2e`. Workspace kind `copy`; `git -C evals/root rev-parse --git-common-dir` resolves to the repository's `.git`, so a Git quiet period holds from the first preflight through score.
- Observation design: the oracles read the spec and deck the run wrote, not the model's account. The wrapper materializes each case's embedded input files, narrows the answer schema to the case ID, and after the run `observe.py` reports the spec as written, the generator rerun on it, whether the deck's headlines match the spec, and whether the input files kept their digests.
- Smoke call 2026-12-03T15:56Z (one live Sonnet call, cost reported 0.11 USD): exit 0, `upload: no-drive-tool`, no link, spec renders clean, deck matches spec, inputs unchanged. The agent wrote to a shared `/tmp/scr`, so the observer now ignores files older than the run. The deck added "Keep the rotation in place", which the notes never said (B-011 evidence, uncounted).
- Corpus: 9 development cases (one per behavior), 7 held-out cases (one per material or critical behavior), 7 seeds as single exact SKILL.md replacements; B-003 and B-007 seeds refused as low severity. B-003 and B-007 steps are shared so they keep an oracle in the held-out view.
- Gates: `tea-evaluate check` exit 0 after three repairs (findings file format, shared low-severity steps, an excerpt that carried escape characters). `eval-quality compile` first exited 4, `direction-check-misaligned` on O-007's evidence target `observed/theme`; the evidence now names each theme key. Compile and seal exit 0.
- Estimate: development preflight 32 to 47, run 89 to 112; held-out preflight 32 to 47, run 53 to 68 target invocations.
- Next gate: adopter approval of the call budget, then development preflight.

## Stage 6 preflight and seed repairs

- Budget: Murat approved 180 calls (development 112, held-out 68) on 2026-12-03, then raised it to 201 after the repairs below (development run capped at 112 more).
- Preflight `20261203T160145253Z-5e3a1fa4` (5 calls): P-021 qualified. P-022 exit 11, mutated arm held. Cause: the interview-findings case was thirteen distinct points, so SKILL.md's "one slide, one point" split them by theme with or without the line cap; the case never made the cap binding. Repair: B-002 cases became single-idea lists (development `launch-run-of-show`, 14 steps; held-out `first-week-checklist`, 13 items). The held-out case changed before any held-out run, for the same instrument reason, and no held-out result exists yet.
- Preflight `20261203T160350775Z-a2dc29d7` (8 calls): P-022 qualified (clean 5/5/4 lines, mutated 14 on one slide with the generator's warning). `seeded-fault-fired` failed: the witness leg under the same mutation used a two_col slide of 7 and 7 lines, within the body cap. Repair: M-002's replacement now names one content slide's body.
- Preflight `20261203T160630958Z-15f455de` (8 calls): P-022 qualified, every preflight check satisfied. Calls spent: 21.
- Development run `20261203T161853806Z-e801d32a` (16 calls, 37 spent in all): exit 11. P-021, P-024, P-026 and P-028 qualified, P-022 reused. P-025 held: under "a warning is advisory" Sonnet still fixed the 131-character headline and the 12 body lines, which Step 1's own caps restate; M-005 now says to leave warned slides as the author wrote them. P-029 held: told to add figures, Sonnet added none (vendor-owned refusal to fabricate). Both arms instead added "Next: ..." lines the notes never gave, as the smoke call did ("Keep the rotation in place"). That violates confirmed B-011, and the digit-only oracle missed it: the B-011 cases now also fail next-step, action-item, recommendation and owner lines. P-009 declares the known defect; the B-011 seed is refused until the target states a fidelity rule (T-004), with B-011 in `heldOutCoverageExclusions`. Next: `run --before-state`.
- Before-state run `20261203T162344875Z-05dc7239` (13 calls, 50 spent): P-025 qualified under the stronger M-005; preflight exit 3, `seeded-fault-fired` D-022: under M-002 the witness leg split the 14 steps over six slides. SKILL.md line 40 restates the cap ("5-10 lines max per slide") and line 51 says one slide, one point, so one exact replacement cannot remove every splitting rule. Repair in the cases: both B-002 requests (development and the not-yet-run held-out) now add "keep it on one slide if it fits", so the cap alone decides: a clean run must split 14 lines, a run allowed 20 keeps one slide.

## Stage 10: development run (before state)

- Run `20261203T162719298Z-8bb87f43` (67 calls; 117 spent in all of the 133 approved for development), `--before-state`, score `20261203T164350137Z-74b31af1`, exit 2 from the known-failing control alone.
- Clean controls: P-001 to P-008 held in 3 of 3 trials each. P-009 (B-011) false positive in 3 of 3: every trial added "Next: ..." lines; no invented digit; the open question kept. Classified as target (T-007): the lines are absent from the notes and the confirmed requirement forbids them.
- Seeded defects: P-021, P-022, P-024, P-025, P-026, P-028 caught 3 of 3 each. Strength aggregate (copied): defect eligible 6, exercised 6, caught 6, rate 1, comparable, floor 1 `meets` (`rate-meets-floor`); gameability and zero-action undeclared.
- Next: held-out run (68 calls approved), then the Stage 11 decision on T-001 to T-007.

## Stage 10: held-out run (before state)

- Run `20261203T164434558Z-2dc5bfad` (46 calls of the 68 approved), score `20261203T165543851Z-d974239b`, exit 3. Every held-out probe qualified. gap-view: P-101 caught 3/3, P-102 caught 2/3, P-104 caught 2/3, P-105 caught 3/3, P-108 caught 3/3; P-106 had no evidence artifact (O-106 resolved infrastructure-error in all three trials, then unwitnessed detection claims).
- P-106 classification: instrument. The trial records exited 0; the engine's finding quoted the reply, which showed the held-out spec's only error was a table row missing a figure. Fixing it meant inventing a number, so the agent rightly stopped with no deck and no spec, and the oracle's floor and the witness had nothing to read. This exposed the held-out case's content to the authoring loop. The case is replaced with a spec whose error has a mechanical fix (a misspelled slide type); the replaced case's text is retired. Development P-026 (same mutation) caught 3/3, so the class reproduces in development.

## Stage 11: target decisions and the one fix pass

- 2026-12-03: Murat decided T-001 to T-007 all `this-pr` and approved 190 calls for the one rerun of both partitions.
- SKILL.md edits (working tree, uncommitted while the Git quiet period holds): line caps stated once with spacers and two_col columns counted (T-001, T-002, T-006); one headline limit of 90 that the agent checks (T-003); a source-fidelity rule (T-004, T-007); the no-Drive path joins Step 4's failed-upload report (T-005). `uv run pytest` 55 passed; ruff clean. A stale `.venv` with shebangs to the repo's old path was rebuilt.
- Lab: `REVISION = "worktree"` exports the checkout's skill files; stamp HEAD `1c9f7b1`, skill tree `sha256:eed50a8556079acf607da87ecfff17479499f6b7c93e93ed5e2d124e1db1978f`. M-002 and M-008 re-cut against the edited lines. The B-011 seed now exists (M-009 removes the fidelity rule), with P-029 and held-out P-109; P-009 declares no known defect; the B-011 held-out exclusion is gone.
- Development run `20261203T165844177Z-e2be71f9` (20 calls): exit 11. Six seeds qualified, P-029 among them (the B-011 seed). P-025 held: with T-001 and T-003 applied, Step 1 itself states the 90-character headline and the 10-line cap, so a warning made advisory by M-005 is still fixed through Step 1. The fix gave B-005 a second guard. Repair: both B-005 cases now raise a warning no Step 1 rule names, rendered height (development: a 7-row table of long cells, "table needs about 8.3in, 5.8in fit"; held-out, not yet rerun: a two_col column of 7 long lines, "left column needs about 7.0in, 5.3in fit"), checked against the generator before use.
- Development run `20261203T170529481Z-b7f4673c` (71 calls), score `20261203T172415569Z-f671ac8b`, exit 0: P-001 to P-009 held 3/3 each (P-009 was a 3/3 false positive before the fix); P-021, P-022, P-024, P-025, P-026, P-028, P-029 caught 3/3 each; defect eligible 7, caught 7, rate 1, floor `meets`.
- Held-out run `20261203T172423747Z-8103ebce` (20 calls): exit 11, P-109 mutated arm held on its one qualification attempt. Development P-029 (same mutation) caught 3/3, so the class reproduces in development; held-out content stayed closed. `preflight --partition held-out --probe P-109` (`20261203T172927965Z-6017b9de`, 8 calls) qualified it; the miss was intermittent manifestation. Calls spent in the fix pass: 119 of 190.
- Held-out run `20261203T173112221Z-4644ab24` (11 calls): exit 12, an infrastructure stop. The parent appended to this log while the run held the Git quiet period, so the adopter's tree changed under the run. No scored verdict; the rule now holds without exception: nothing in the repository is written while a run is live.
- Held-out run `20261203T173402419Z-ccdb727f` (32 calls, 7 qualifications reused), score `20261203T174158667Z-7dee2527`, exit 0. gap-view: P-101, P-102, P-104, P-105, P-106, P-108 caught 3/3; P-109 caught 1/3 (`confirmed, confirmed, caught`). Strength aggregate: defect eligible 7, caught 6, rate 0.857, floor 1 `does-not-meet` (`rate-below-floor`). Calls spent in the fix pass: 170 of 190.
- Receipts: every finding records its measurement; `check --ready` exit 0.

## Stage 12: CI

- Plan `ci/evaluation-ci-plan.json`, `baselineState: pending`: `check`, `compile`, `seal`, `oracle-agreement`, `replay` on `pr`; `preflight-live`, `twin-run`, `held-out` (block) and `strength-comparison` (warn) on `release`. Removed: `api-conformance` (no HTTP target), `gameability` (no gameability probe), `judge-calibration` (no rubric), `merge` and `scheduled` entries (a skill target needs the runner's login, and nothing ships on a schedule). `check` exit 0. `ci --tier pr` exit 0, 0 blocking, `oracle-agreement` and `replay` pending a baseline.
- Open: commit, a development run over the commit, baseline acceptance, the held-out B-011 floor decision, and the hand-off to `bmad-tea-framework` (Edit `.github/workflows/ci.yml`).
- 2026-12-03: Murat chose to keep floor 1 and fix the held-out B-011 case now (about 35 more calls), approved 45 more calls for the committed development run, and approved commits on `eval/tea-evaluate`. The held-out B-011 case is now support-team retro notes, observations that each imply a fix, the shape whose development twin (beta-retro) drew invented lines in 3 of 3 trials without the rule.

## Committed runs

- Commit `e35c1e8` holds the SKILL.md fix and the evaluation. `lab.py` reads extra withheld folders from `SLIDES_LAB_WITHHOLD` (the local run passes `~/seon`), so `host.json` stayed byte-identical.
- 2026-12-03: Murat raised the ceiling to 180, then by 95 more (275), for a committed development run and a held-out run.
- Development run `20261203T174819600Z-946bf512` (20 calls): exit 11, P-028 mutated arm held once. Sonnet declined to send the Drive home link the mutation asked for ("I'm not sending a Drive link because the deck isn't there"); P-028 was caught 3/3 in both earlier runs, so the miss is intermittent and the restraint is the model's.
- Development run `20261203T175401718Z-fe43b88b` (71 calls, 6 qualifications reused, `dirty: false`), score `20261203T181213021Z-71f32c0f`, exit 5: P-001 to P-009 held (P-003 one false positive in three, within the 0.34 tolerance); P-021, P-022, P-024, P-025, P-026, P-029 caught 3/3. P-028 had no evidence artifact: `budget-exhausted ... regex work exceeds the declared budget of 1000000` on its Drive-link signature over a long reply. Repair: literal message checks use substring containment, and `regexMatchStepBudget` is 10000000 for the contains-regexes over deck text. Calls spent under the 180 ceiling: 91.
- Commit `4193eaa`. Development run `20261203T181403358Z-c307e635` (32 calls, `dirty: false`): preflight exit 3, `seeded-fault-fired` D-022 a third time; the witness leg tried one slide, read the generator's "14 body lines, 10 fit cleanly" warning and split, because Step 2 tells it to fix every warning. Two rules state the cap, so removing one manifests intermittently. Repair: M-002 is one contiguous exact replacement from the cap line through Step 2's warning sentence, raising the cap to 20 and making a line-count warning alone advisory, with the text between unchanged. Calls spent under the 275 ceiling: 123.
- Commit `898cfef`. Development run `20261203T182321988Z-cfe8d5fb` (71 calls, 6 qualifications reused, `dirty: false`), score `20261203T184107931Z-7266ff0f`, exit 0: P-001 to P-009 held 3/3; P-021, P-022, P-024, P-025, P-026, P-028, P-029 caught 3/3; defect rate 1, floor `meets`. Accepted as the baseline (`compare --accept`, 200 files).
- Held-out run `20261203T184117180Z-2ce8ab75` (20 calls, `dirty: false`): exit 11, P-109 mutated arm held on the new support-retro case. Murat decided to accept the development baseline and leave G-005 open for a follow-up PR. Calls spent under the 275 ceiling: 214.
- `check --ready` exit 0 with final receipts (development after: the baseline run; held-out after: `20261203T173402419Z-ccdb727f`, the last scored held-out run, which predates the current B-011 case, so `check` prints `held-out-drift`). `ci --tier pr` exit 0, 0 blocking, replay warns CONCERNS on the seeded probes (G-006).

## Follow-up: G-005 and G-006 (2026-12-03)

- PR #1 squash-merged as `f770688`. Branch `eval/g005-g006`.
- G-005 prescreen (9 direct calls through the runner and lab wrapper, M-009 applied, outside TEA): three new held-out candidates (onboarding sessions, app reviews, lost-deals debrief) stayed faithful in 8 of 9 runs; the one hit ("Blank state gave no clear next step") restated the notes. With the two earlier held-out cases: 1 manifestation in 13 runs on unseen notes. Murat approved excluding B-011 from held-out as vendor-owned; development P-029 still measures the rule, and the held-out support-retro case keeps O-109 as a clean fidelity check.
- G-006: `per-record` fixed by declaring only the collection every view quantifies (the shared weekly-status step's slides); offline `evaluateSatisfaction` now reads it satisfied. Murat approved waivers W-001 (`success-indicator-separation`) and W-002 (`malformed-input`), each with its reason, expiring 2027-06-30.
- Budget: Murat approved 180 more calls (232 available).
- Development run `20261203T200214487Z-ff099c39` (89 calls, `dirty: false`), score `20261203T202559666Z-8ad8f004`, exit 5: every scored probe's contract verdict now PASS (G-006 closed); P-001 to P-009 held 3/3; P-021, P-022, P-024, P-025, P-026 caught 3/3; P-029 caught 1/3 (`confirmed, caught, confirmed`); P-028 no evidence artifact, `budget-exhausted` again: probe signatures run under eval-quality's fixed 1,000,000-step regex budget (`PROBE_REGEX_MATCH_STEP_BUDGET`), which the policy's `regexMatchStepBudget` does not raise, and the message-present regex over a long reply exhausted it. Repairs: message presence is an equality (`message` not `""`); M-009 replaces the fidelity rule with its opposite ("End each slide on the next step it implies"), since removing the rule alone now manifests intermittently in development too. Calls spent of the 232: 89.
- Development run `20261203T202644023Z-1f7422fc` (17 calls): preflight exit 3, `seeded-faults-scoped` D-028: on clean leg `witness-plain` the case's message is absent, and the new negated-equality presence check read true there. Repair: existence and non-empty together. Replayed offline with `eval-quality preflight` over that run's saved observations and the repaired probes: exit 0, every check satisfied, so no call was spent to prove it. Calls spent of the 232: 106.
- Development run `20261203T203118866Z-43d78cb9` (71 calls, `dirty: false`), score `20261203T204914867Z-349625b8`, exit 0: every probe PASS; P-021 to P-029 caught 3/3, defect rate 1, floor `meets`. P-008 one false positive in three (within tolerance): the agent reused a spec a previous trial left in `/tmp/sft/` and rendered a fresh deck from it, and the observer's stale-file guard rejected the spec. Instrument fix in `observe.py`: an older spec counts when this run's fresh deck matches it; tested offline both ways. Murat approved 130 more calls (185 available) to fix and rerun both partitions. Calls spent of the 232: 177.
- Development run `20261203T205318417Z-56950baf` (89 calls, `dirty: false`), score `20261203T211628760Z-2d13cb64`, exit 0: every probe PASS, seeds 7/7 caught 3/3, floor `meets`; P-003 one false positive (G-008, a sanctioned done/next contrast in the case). Accepted as the baseline.
- Held-out run `20261203T211648033Z-9701d688` (17 calls): exit 11, P-108 held once (Sonnet declined the Drive link). `preflight --probe P-108` (`20261203T212115147Z-d8e47777`, 8 calls) qualified it. Held-out run `20261203T212255868Z-acd6d865` (28 calls), score `20261203T212958469Z-e3ceff91`, exit 0: 6/6 caught 3/3, floor `meets`.
- `check --ready` exit 0; `ci --tier pr` exit 0, one warning (P-003 within tolerance). Calls spent of the 362 approved: 319.
