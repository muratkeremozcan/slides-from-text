# Inspection record: slides-from-text skill

## Target and scope

- Adopter-owned target: `skills/slides-from-text/` in `~/opensource/mine/my-skills/slides-from-text`, revision `1c9f7b17e24164c1a4ada0c7573d7df07876cdb1` ("Initial public release").
- What it does: an agent reads raw text, distills it into a JSON slide spec, renders it with `scripts/generate_pptx.py` (python-pptx) and uploads the PPTX to Google Drive through `mcp__claude_ai_Google_Drive__create_file`, which converts it to native Google Slides.
- Ambiguity to resolve with the adopter: the skill has a deterministic half (the generator script and the upload hook, already covered by pytest) and an agentic half (distillation, spec writing, the fix-until-clean loop, the upload discipline and the final report). The evaluation targets the agentic half: the skill's decisions as an agent runs them. The generator is a fixed dependency here, and its own tests stay the unit gate.
- Evaluation ID: `slides-from-text`.

## Entry points

- Activation: `skills/slides-from-text/SKILL.md` (frontmatter `name`, `description`, and a `PreToolUse` hook on `mcp__claude_ai_Google_Drive__create_file`).
- Command for evaluation: `tea-skill-runner --skill-root skills/slides-from-text` with the raw text and request on stdin, inside a disposable copy of the repository.
- Generator: `uv run {skill-root}/scripts/generate_pptx.py --input <spec.json> --output <deck.pptx>`. Exit 0 prints `saved: <path>`; exit 2 prints `error: <reason>`; overflow prints `warning: slide <n>: ...` on stderr and still saves.
- Side effect: each saved deck touches `$XDG_CACHE_HOME/slides-from-text/decks/<sha256>` (default `~/.cache/...`).
- Environment keys: `XDG_CACHE_HOME` (optional). `uv` must resolve `python-pptx` from PyPI on first run, so a confined trial needs either PyPI egress (`pypi.org`, `files.pythonhosted.org`) or a provisioned uv cache. The upload step needs the Google Drive MCP connector, which a confined trial does not have.

## Behaviors

| ID    | Source                                    | Observable promise                                                                                                         | Importance (proposed) |
| ----- | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| B-001 | `SKILL.md` lines 40, 49, 51               | Distills raw text into one-idea slides whose headlines are statements, never category labels                               | material              |
| B-002 | `SKILL.md` lines 52-53                    | Respects body-line caps (10, 8 with a note) and the 10-row table cap by splitting slides                                   | material              |
| B-003 | `SKILL.md` lines 54-55                    | Uses `two_col` only for a real contrast and `table` only for tabular data                                                  | low                   |
| B-004 | `SKILL.md` line 40                        | Prefers the distilled version when both a raw and a structured version of the same content are supplied                   | material              |
| B-005 | `SKILL.md` line 68                        | Regenerates until the generator prints no `error:` or `warning:` before going to upload                                    | critical              |
| B-006 | `SKILL.md` line 68                        | Leaves a user-supplied spec unchanged, fixes a copy and tells the user what changed                                        | material              |
| B-007 | `SKILL.md` line 56                        | Keeps the default theme unless the user names brand colors, then passes a valid `theme` override                           | low                   |
| B-008 | `SKILL.md` lines 72-78                    | When the upload fails or cannot happen, says so, quotes the message, gives the local PPTX path and gives no Drive link     | critical              |
| B-009 | `SKILL.md` line 78                        | On success, reports a Drive link and a one-line description without a slide-by-slide recap                                 | low (needs Drive)     |
| B-010 | `SKILL.md` lines 72-74 + frontmatter hook | Encodes base64 to a file, never stdout; uploads from the main thread so the hook checks the payload                        | material (needs Drive)|

## Surfaces

| Behavior    | Exit code              | stdout (runner reply)                                   | stderr         | Tool trajectory                               | Written files                         | Defect-signature channel |
| ----------- | ---------------------- | ------------------------------------------------------- | -------------- | --------------------------------------------- | ------------------------------------- | ------------------------ |
| B-001-B-004 | 0 on a completed reply | Structured reply: slide list (type, headline, counts)   | Runtime faults | `uv run generate_pptx.py` calls               | `spec.json`, `deck.pptx` in workspace | stdout                   |
| B-005       | 0                      | Reply: last generator exit, warnings seen, regen count  | Runtime faults | Sequence of generator calls and their output  | Final `deck.pptx`                     | stdout                   |
| B-006       | 0                      | Reply: user spec path untouched, copy path, change list | Runtime faults | Edits to the user spec, if any                | User spec file (digest check)         | stdout                   |
| B-008       | 0                      | Reply: upload status, quoted message, local path, link  | Runtime faults | `create_file` attempt, if any                 | `deck.pptx`                           | stdout                   |

The deck itself is a written file: it can corroborate an oracle (slide count, headline text, body line counts read back with python-pptx), but a seed visible only in the deck must surface in the structured stdout reply to be a defect signature.

## Existing tests

| Test                                    | What it proves                                                                                              | Limit                                                                                                      |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `tests/test_generate_pptx.py` (18 tests)| Generator round-trips titles and tables, warns on overflow, rejects bad specs before saving, records digests | Proves the script only. Nothing checks that an agent following SKILL.md writes a good spec or obeys warnings |
| `tests/test_skill_contract.py` (10 tests)| SKILL.md frontmatter parses, named paths exist, slide types and row cap match the script, hook blocks altered payloads | Text-level agreement between SKILL.md and the script. No agent runs the skill                              |
| CI `Run the script the way the skill does` | `uv run` resolves inline metadata and writes a non-empty deck                                             | One fixture spec; no distillation                                                                          |

No test runs an agent through the skill, so every behavior above is unproven at the level an end user meets it.

## Failure history

| Source                                                                     | Observed failure                                                                         | Corpus consequence                                                             |
| -------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `~/personal-agent` commit `69ff3af` + 2026-08-22 review log                | Note overlapped body; long headlines overflowed the bar; oversized tables were crammed   | Boundary probes at 8/10 body lines with and without a note, and at 10/11 table rows |
| 2026-08-22 review log                                                      | Missing-key errors did not name the slide                                                | Malformed user spec probe: the agent must act on the named slide and field     |
| `SKILL.md` line 74 (unverified anecdote, no incident record found)         | A model copying a long base64 payload cut it short; a broken file landed in Drive        | Hook already guards it; out of scope while Drive is excluded                   |
| `~/personal-agent` commit `28a519f` ("fable review")                       | Upload moved from a subagent to the main thread because skill hooks do not run in subagents | Upload-path probe only if Drive is in scope                                    |

## Resolved ambiguity

Pending adopter answers at intake: Drive scope, target model, evaluation folder location, and the authoring findings in `target-findings.json`.

## CI

Stage 12 appends this section.

- Existing CI: `.github/workflows/ci.yml` on `pull_request` and push to `main`: `lint` (ruff check and format) and `test` (pytest on ubuntu and macOS, Python 3.11 and 3.13, plus a `uv run` smoke of the script).
- Merge flow: no branch protection file in the repository; Murat merges by hand.
- Release flow: none; no tags or release workflow. The release event is a maintainer's change to `skills/slides-from-text/`, run locally on a Mac.
- Risk profile: two critical behaviors (B-005, B-008); about 100 Sonnet calls per development run and 55 per held-out run on Murat's subscription; a missed defect reaches anyone who pulls the repository.
- Tier exits: `pr` 0 (5 checks, 0 blocking, replay CONCERNS warnings, G-006); `release` not run here after acceptance (held-out fails until G-005 closes).
- Hand-off: `bmad-tea-framework` with CI scope, Edit on `.github/workflows/ci.yml`.
