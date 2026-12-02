# construction-os-intake-router

Intake router that reads inbound construction messages and labels them for a downstream workflow. Pass 0 of Construction OS: an intent classifier with an eval harness, so its accuracy is measured rather than assumed.

**Status:** prototype  
**Design:** [`design/construction-os/intake-router`](https://github.com/justinyurasits/design/tree/main/construction-os/intake-router)

## Run it

The API key is read from `ANTHROPIC_API_KEY`; copy `.env.example` to `.env` and fill it in. `.env` is never committed.

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python classify.py --limit 5     # the first 5 dev items
.venv/bin/python classify.py               # all 210 dev items
```

`classify.py` writes one row per item to `results.csv` (not committed): the model's raw output, the parsed labels, scores, lead and flags, and the model, effort, `spec_version` and a short hash of the prompt (`prompt_sha`). A reply that isn't valid JSON is recorded with `parse_failure = yes`, and an API error with `api_error = yes`; the run keeps going either way. `--model` picks another model. `--final` runs the sealed test half instead of dev, and each final run adds a line to `final_runs.csv`, which is committed.

## Test it

```
.venv/bin/python -m unittest discover -s tests -t .
```

Unit tests for the loader (the dev/test seal) and for prompt filling and output parsing. None of them calls the model. Planned: a test that `prompts/spec_prompt.md` matches the design copy, and unit tests for the decision code.

## Layout

| Folder | What it holds |
| --- | --- |
| `data/` | `labeled_set.csv`: 350 synthetic labeled messages, 25 per intent, with a 60/40 dev/test split |
| `prompts/` | `spec_prompt.md`: the classifier prompt (v1). Placeholders like `[[text]]` are filled by string replace |

## About the dataset

The messages are synthetic: generated, then reviewed and labeled by hand (`origin = generated-and-reviewed`). Scores on this set measure the spec and prompt on invented messages, not on real traffic.

- Multiple labels are separated by `|`, for example `vendor_invoice|owner_change`. `lead` is always one of them.
- `split` is `dev` (210 rows) or `test` (140 rows). Tune against dev only. The test half stays sealed and is run once at the end. Scripts load dev rows by default; test rows need an explicit `--final` flag. All 350 rows are in this one file, so sealing is a rule the code enforces, not a separate file.
- Record flags (`has_matching_po`, `has_exhibit_b`, `authorized_change_exists`, `within_allowance`, `amount_usd`) stand in for a records lookup and are typed by hand.
- `expected_hold` is whether decision code should hold the item for a person.
- `spec_version` ties each row to the spec revision it was labeled against.

## How work happens

Every change starts as a GitHub issue and lands through a pull request. Design changes happen in the design repository first. See [CLAUDE.md](CLAUDE.md).
