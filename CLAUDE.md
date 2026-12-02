# construction-os-intake-router

<!-- standard: design/_template/repo/CLAUDE.md v1.7
     Sections 1–6 are the standard: copy them unchanged, filling in only the <angle brackets>.
     Section 7 is this repository's own. To change a standard rule here, say so under
     "Overrides" in section 7, with the reason. -->

## 1. What this is

The code and data for the Construction OS intake router (Pass 0): an intent classifier with an eval harness that reads inbound construction messages and labels them for a downstream workflow. Part of Construction OS.
Status: prototype.

## 2. Design

The design docs for this repository are in the `design` repository, cloned next to this
one, at `../design/construction-os/intake-router/`. Pull it before planning. In a git worktree,
`../design` means next to the main checkout, not next to the worktree.

Before proposing work, read in this order (skip any the project doesn't have yet):

1. `../design/construction-os/brief.md`: why it exists and for whom
2. `../design/construction-os/product-spec.md`: what the product must do, by capability ID
3. `../design/construction-os/architecture.md` and `principles.md`: how the parts fit, and
   the rules every design decision follows
4. `../design/construction-os/intake-router/brief.md` and `spec.md`: who this component is for,
   and what it must do
5. `../design/construction-os/intake-router/design.md`: how it works, and the decision log
6. `../design/construction-os/intake-router/<slice>-design.md`: the build design for the slice
   the issue belongs to
7. `../design/construction-os/intake-router/plan.md`: the milestones still ahead

- **Design leads, code follows.** If the work needs a change to what the product does,
  to a requirement or to the architecture, stop and propose the change. Once Justin
  approves it, make it in the Claude Doc (synced files) or in a pull request in `design`
  (repo-authored files), and build against it after it's merged. Never put a design
  change in this repository's pull request, and don't build ahead of the design.
- **Working in `../design`.** Before changing anything there (a design pull request, a
  sync or a roll-up), read `../design/CLAUDE.md` and follow it. It has the sync steps,
  including `python tools/build_docs.py` and `python tools/validate.py`.
- **When the design is silent, ask.** Don't improvise behavior, copy or scope.
- **When the design and this repository disagree, say so.** Don't guess which is right.
- A synced design file starts with a header naming its Claude Doc. If the two differ,
  the Claude Doc is current.

## 3. How work happens

- **The issue is the plan.** Work only from a GitHub issue, and read it first
  (`gh issue view <N>`). The issue authorizes the work; the spec and design constrain
  how it's done. If they conflict, stop and say so. With no issue, write the work up as
  a proposed issue and wait.
- One issue, one branch, one pull request. Branch name: `issue-<N>-<short-description>`.
- Anything outside the issue gets a new issue. Don't widen the scope.
- Never commit to `main`. Never merge: Justin reviews and merges.

## 4. Checks

- Run the checks listed in section 7 before opening a pull request, and paste the
  results into it.
- A failure is never ignored. Either the change is wrong or the check is; say which.
- Never change an expected result to make a check pass. Report the mismatch and stop.

## 5. Every pull request

Fill in `.github/pull_request_template.md`:

- `Closes #<N>`, and what changed and why, in plain English.
- How each acceptance criterion in the issue was checked.
- **Decisions (proposed):** choices made while coding: the decision, the options, why,
  and what would change it. Merging the pull request approves them. That covers
  implementation choices inside the issue only. A decision that changes a requirement,
  the architecture, a security boundary or documented behavior is a design change
  (section 2): stop and propose it instead.
- **Build notes:** what you did, what broke, what it taught.

## 6. Roll-up, ask before, never

**Roll-up.** Ask "Roll up to design?" when a pull request you opened is merged, when an
issue or milestone is done, and about every ten turns of work since you last asked.

- On yes: collect Decisions and Build notes from pull requests merged since the last
  roll-up (the latest "Roll-up:" line in the component's `build-log.md`). Propose
  decisions for the `design.md` decision log and findings for `build-log.md`, ending with
  the line `Roll-up: <repo> #<first>–#<last>`. Also propose any lesson that generalizes
  beyond this work for the project's `principles.md`, under the principle it serves or
  flagged as a candidate new one. For files synced from Claude Docs, add
  them as suggestions in the Claude Doc if you have the Docs connector; otherwise give
  Justin the text to paste. For repo-authored files, open a pull request in `design`.
- Every roll-up also checks for drift. For each synced file in the component and its
  project, compare the `rev` in its `sync-manifest.yaml` with the Claude Doc's current
  revision, and offer a sync pull request in `design` for any doc that has moved ahead.
  Without the Docs connector, list those docs and their links from `../design/DOCS.md`
  and ask Justin to check them.
- On no: don't ask again for another ten turns.
- Nothing enters the design record until Justin approves it.

**Ask before:**

- adding a dependency
- changing a prompt, tool description, rubric, or anything else that changes what a
  model decides
- anything not in the issue

**Never:**

- read, print or edit `.env`. Secrets live only there; `.env.example` holds key names only
- commit secrets, API keys or real customer data
- rewrite git history

## 7. This repository

*The only section that differs between repositories.*

- **Layout:** `data/` holds `labeled_set.csv`, the 350 synthetic labeled items (210 dev, 140
  sealed test). `prompts/` holds `spec_prompt.md`, the classifier prompt that runs; the
  design copy is `../design/construction-os/intake-router/classifier-prompt.md`. Code
  files (`classify.py`, `decide.py`, `score.py`, `config.json`) go at the repo root as they
  are built. README.md describes the same folders for people.
- **Run:** `.venv/bin/python classify.py [--limit N] [--model NAME]` writes `results.csv`
  (dev rows only). `--final` runs the sealed test half and logs the run to `final_runs.csv`;
  never use it except for the one sealed run. The API key is read from the
  `ANTHROPIC_API_KEY` environment variable, loaded from `.env`.
- **Checks:** `.venv/bin/python -m unittest discover -s tests -t .` (no model call). Planned:
  a test that `prompts/spec_prompt.md` matches the code block in the design copy, and unit
  tests for `decide.py` (plain code, no model call).
- **Conventions:** Python 3. Domain language: an *intent* is a category from the spec; a
  *label* is an intent assigned to one message; the *lead* is the label that decides
  routing and is always one of the labels. Multiple labels in the CSV are separated by `|`.
  Record flags (`has_matching_po`, `has_exhibit_b`, `authorized_change_exists`,
  `within_allowance`, `amount_usd`) are given, never inferred from message text. The model
  only classifies: hold, route and log are decided by code outside the model. Tune against
  `split = dev` only; the `test` half is sealed and run once, at the end. The sealing is a
  rule, not a separate file, so never print, open or inspect rows where `split = test`.
  Scripts load only `split = dev` by default; test rows load only with an explicit `--final`
  flag, and each final run is logged.
- **Overrides:** None.
