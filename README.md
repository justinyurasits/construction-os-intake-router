# intake-router

Intake router that reads inbound content and labels it for a downstream workflow.

Pass 0 of a larger Construction OS build: an intent classifier with an eval harness, so its accuracy can be measured rather than assumed. It uses construction data only and stops at labels plus a simulated routing record.

The design lives in a separate repo: [intake router design docs](https://github.com/justinyurasits/construction-os-design/tree/main/construction-os/intake-router) (the spec, build guide and prompt design). This repo holds the code and the data.

## Status

Dataset and prompt only. `classify.py`, the decision code and the scorer are not written yet.

## What's here

| Path | What it is |
| --- | --- |
| `data/labeled_set.csv` | 350 labeled inbound messages, 25 per intent, with a 60/40 dev/test split |
| `prompts/spec_prompt.md` | The classifier prompt (v1), derived from the intent spec. Placeholders like `[[text]]` are filled in by string replace |

## About the dataset

The messages are synthetic: generated, then reviewed and labeled by hand (`origin = generated-and-reviewed`). Scores on this set measure the spec and prompt on invented messages, not on real traffic.

- Multiple labels are separated by `|`, for example `vendor_invoice|owner_change`. `lead` is always one of them.
- `split` is `dev` (210 rows) or `test` (140 rows). Tune against dev only. The test half stays sealed and is run once at the end.
- Record flags (`has_matching_po`, `has_exhibit_b`, `authorized_change_exists`, `within_allowance`, `amount_usd`) stand in for a records lookup and are typed by hand.
- `expected_hold` is whether decision code should hold the item for a person.
- `spec_version` ties each row to the spec revision it was labeled against.

## Running it

Not yet. The API key will be read from an environment variable and never committed.
