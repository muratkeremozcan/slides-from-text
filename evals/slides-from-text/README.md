# bmad-eval for slides-from-text

The baseline compares the skill with the bare model on the same 16 TEA cases.
`build_cases.py` reads both TEA corpus partitions and embeds the source files in the prompts.
Each case ends at the slide plan. The existing TEA suite covers rendering, source-file
preservation and the upload fallback.

Each full run used three attempts per case or query. Baseline percentages count
`[behavior]` checks only. The `[contract]` checks cover the skill's specific rules
for slide dimensions and the renderer warning gate.

## Results

Claude Opus 5.5 completed the original routing runs and 40 of 48 skill-arm baseline
attempts before the weekly limit stopped it. The limit also stopped the bare arm and
the description and source-grounding comparisons. Those incomplete runs are excluded
from the comparisons below. Codex ran both arms with its default model. The grader
used captured plans and cited the evidence for each expectation.

| Measure | Original | Candidate |
| --- | ---: | ---: |
| Claude standalone trigger | 20/20 | Quota stopped the rerun |
| Claude matrix, 74 installed skills | 9/10 | Quota stopped the rerun |
| Claude matrix, held-out queries | 4/6 | Quota stopped the rerun |
| Codex standalone trigger | 19/20 | 20/20 |
| Codex matrix, 74 installed skills | 7/10 | 5/10 |
| Codex matrix, held-out queries | 4/6 | 3/6 |
| Codex source-grounding variant, fidelity checks | 13/15 | 10/15 |

| Codex baseline | Skill | Bare |
| --- | ---: | ---: |
| Behavior checks | 123/147 (84%) | 107/147 (73%) |
| Contract checks | 6/12 (50%) | 5/12 (42%) |

### What changed

- The suite adds 20 standalone triggers, 10 matrix queries and six held-out matrix
  queries. The held-out file was written before the description edit and excluded
  from tuning.
- The description candidate emphasized creating a native editable Google Slides
  file. It was reverted after the Codex matrix regression. The original missed the
  explicit standup-to-Google-Slides query in Claude on all three attempts. The
  workspace skill won once under its staged name and twice under its plugin name.
  The Codex candidate routed three generic deck queries to `pptx` on all three attempts
  each and still consulted Google Workspace for the standup.
- The source-grounding candidate added a line-by-line check before finalizing
  the plan. It regressed from 13/15 to 10/15 fidelity checks and from 45/48 to
  42/48 behavior checks. All three candidate Q3 plans broadened or added a claim.
  The original skill remains in place.

### Open findings

- Codex's canary reader counts tokens echoed by tools. The original Codex matrix
  counted Google Workspace in three standup attempts that read both skills. Two
  of those final replies emitted the slides-from-text token. The `ve-slides` and
  `cto-filter` queries also read `visual-explainer` and `de-ai` respectively. Treat
  those rows as consultation evidence. The candidate's three PowerPoint
  misroutes were visible in the skill reads themselves.
- The current description triggered on the offline HTML deck request in all
  three Codex standalone attempts. The native Slides wording cleared that case
  while introducing matrix regressions.
- The plans occasionally broadened a source claim or inferred a date, such as a
  calendar week for the weekly status. A grading control changed “error rates
  are back to normal” to “error rates fell to 0.2%.” The fidelity check passed the
  clean plan and cited the invented percentage in the failed plan.
- The planning checks for preserving a spec copy and reacting to renderer
  warnings require an explicit plan. TEA checks the resulting files and renderer
  behavior. Keyword checks only establish whether a piece of text appears. The
  checklist completeness and fidelity checks carry the wider content claims.
- Both arms sometimes reordered first-week orientation tasks. The upload-stop
  check also fails a plan that supplies no link and omits an explicit status line.

## Rerun

The Claude harness keeps `--strict-mcp-config` and `ENABLE_CLAUDEAI_MCP_SERVERS=false`.
Restricted mode exposes only Skill and Read. Verify that the transcript's init event has
`"mcp_servers":[]` before running the suites. The Codex harness uses a fresh config
with an empty MCP server map, apps and web search disabled, and workspace-scoped
reads. A clean-room `codex mcp list --json` returned `[]`.
The completed comparisons used the original process permissions recorded in
their run folders. The rerun configs add file confinement after security review.
Set `harness` to the recorded Claude or Codex configuration for the entire comparison.

```bash
uv run python evals/slides-from-text/build_cases.py
harness=evals/slides-from-text/harness-codex.json

uv run ~/.claude/skills/bmad-eval/scripts/run_evals.py \
  --harness "$harness" --cases evals/slides-from-text/cases.json \
  --skill-path skills/slides-from-text --output-dir .eval-results \
  --mode baseline --label slides-from-text-baseline --runs 3

uv run ~/.claude/skills/bmad-eval/scripts/run_triggers.py \
  --harness "$harness" --skill-path skills/slides-from-text \
  --queries evals/slides-from-text/triggers.json --output-dir .eval-results --runs-per-query 3

for suite in trigger-matrix trigger-matrix-heldout; do
  uv run ~/.claude/skills/bmad-eval/scripts/run_matrix.py \
    --harness "$harness" --skills ~/.claude/skills --project-root . \
    --queries "evals/suites/slides-from-text-routing/$suite.json" \
    --output-dir .eval-results --runs-per-query 3
done
```

Grade each completed attempt using `references/grader.md` in the installed bmad-eval
skill. Write the verdict and cited evidence to `grading.json` in each attempt folder.
Inspect the tool calls behind isolated trigger hits before interpreting the canary scores.
The runners keep each run in its own ignored folder under `.eval-results/`.

Create two skill directories for the grounding comparison.

```bash
mkdir -p .eval-results
comparison="$(mktemp -d .eval-results/grounding.XXXXXX)"
git archive 11dfac9 skills/slides-from-text | tar -xf - -C "$comparison"
prior="$comparison/skills/slides-from-text"
candidate="$comparison/candidate/slides-from-text"
mkdir -p "$comparison/candidate"
cp -R "$prior" "$candidate"
```

Add this bullet to `$candidate/SKILL.md` in Step 1 before the theme rule.

> Before finalizing, check each headline, body line and title-slide date against
> the source. Keep the scope, time frame and decision status in the same line as
> the claim. Leave dates, comparisons and relationships unstated when the source
> leaves them open.

```bash
uv run ~/.claude/skills/bmad-eval/scripts/run_evals.py \
  --harness "$harness" --cases evals/slides-from-text/cases.json \
  --skill-path "$candidate" --variant-path "$prior" --output-dir .eval-results \
  --mode variant --runs 3 --case-ids q3-review,weekly-status,brand-deck,offsite-notes,beta-retro
```

## Local run folders

| Run | Folder under `.eval-results/` |
| --- | --- |
| Claude connector proof | `20261203-180025-slides-from-text-triggers` |
| Claude trigger, original and quota-limited candidate | `20261203-180117-slides-from-text-triggers`, `20261203-180603-slides-from-text-triggers` |
| Claude matrix, original and quota-limited candidate | `20261203-180119-trigger-matrix`, `20261203-180606-trigger-matrix` |
| Claude held-out matrix, original and quota-limited candidate | `20261203-180219-trigger-matrix`, `20261203-180606-trigger-matrix-2` |
| Claude quota-limited baseline and grounding comparison | `20261203-180156-slides-from-text-baseline`, `20261203-180431-slides-from-text-source-grounding` |
| Codex connector proof | `20261203-180647-slides-from-text-triggers` |
| Codex baseline | `20261203-180736-slides-from-text-codex-baseline` |
| Codex trigger, original and candidate | `20261203-180736-slides-from-text-triggers`, `20261203-180813-slides-from-text-triggers` |
| Codex matrix, original and candidate | `20261203-180737-trigger-matrix-2`, `20261203-180813-trigger-matrix` |
| Codex held-out matrix, original and candidate | `20261203-180737-trigger-matrix`, `20261203-180813-trigger-matrix-2` |
| Codex grounding comparison | `20261203-180813-slides-from-text-codex-source-grounding` |
