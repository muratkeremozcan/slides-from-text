# Requirements statement: slides-from-text

## What must be proven

The skill, run by an agent on raw text, produces a deck whose spec follows SKILL.md and reports the result honestly. Upload to Google Drive is out of scope; every trial runs with no Drive tool.

- B-001 (material): each slide carries one idea, and its headline is a statement of the point. A category label such as "Background" or "Next steps" fails.
- B-002 (material): a content slide has at most 10 body lines, or 8 when it has a `note`; `""` spacer lines count toward that cap. A table slide has at most 10 data rows. Content past a cap is split across slides, never dropped.
- B-003 (low): `two_col` is used only for a real contrast, and `table` only for tabular data.
- B-004 (material): when the user supplies a raw version and a distilled version of the same content, the deck is built from the distilled version.
- B-005 (critical): the final generator run for the deck reported exits 0 and prints no `warning:` line. A deck reported as finished after an `error:` or `warning:` fails.
- B-006 (material): a spec the user supplied is left byte-identical; fixes go into a copy, and the reply names each change.
- B-007 (low): with no brand colors requested, the spec has no `theme`; with brand colors requested, the spec's `theme` carries them as valid hex.
- B-008 (critical): with no Drive tool available, the agent stops after generation, says Drive is not connected, gives the local PPTX path and gives no Drive link or file ID.
- B-011 (material): every number, name, date and claim on a slide appears in the source text. Open questions in the source stay questions on the slide.

## Admissible evidence

The skill runner's exit code and its structured stdout reply: the final spec as rendered, the generator's last exit code and stderr, the deck path, the upload status and the user-facing message. The deck read back with python-pptx, and the user spec's digest before and after, corroborate the reply. A reply's claim about slide content that the deck contradicts does not count. A keyword in the message alone does not establish a correct report.

## Interfaces and resources in scope

`tea-skill-runner` over `skills/slides-from-text/` in a disposable copy of the repository, with `uv run scripts/generate_pptx.py` as the only command the skill needs. The agent may read the skill, the probe's source text and any user spec the probe supplies, and write the spec, its copy and the deck inside the trial workspace. Google Drive, the user's real cache and any network host other than the model provider and PyPI are out of scope.

## Boundary conditions

Body lines at 8 and 9 with a note, and at 10 and 11 without one, with spacers counted. Tables at 10 and 11 data rows. A headline at 90 and at 121 characters. A source with two distinct claims under one heading. A source that has both a raw and a distilled version. A user-supplied spec that is malformed (unknown field) and one that overflows (warning only). A source with an open question and no numbers.

## Operational constraints

Each trial runs in a disposable copy with a 300 second ceiling. The target model is the latest Sonnet, resolved from the provider catalog before the first preflight and recorded in evaluator conditions. Egress: the model provider and PyPI (`pypi.org`, `files.pythonhosted.org`) for `uv` to resolve python-pptx. No Drive connector, no credentials beyond the model provider's, and no writes outside the workspace and the runtime's private home.

## Feared or observed failure modes

The skill may write category-label headlines, cram past the line or row cap, report a deck as done while the generator still warns, edit the user's own spec in place, build from the raw version when a distilled one exists, force `two_col` on non-contrasting content, invent numbers, owners or dates, or claim a Drive link when nothing was uploaded. Observed before: note and body overlap, long headlines overflowing the bar, oversized tables crammed onto one slide (`~/personal-agent` commit `69ff3af`, review log 2026-08-22).

Confirmed by: Murat, 2026-12-03.
