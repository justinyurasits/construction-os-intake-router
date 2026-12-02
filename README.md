# construction-os-intake-router

Intake router that reads inbound construction messages and labels them for a downstream workflow. Pass 0 of Construction OS: an intent classifier with an eval harness, so its accuracy is measured rather than assumed.

**Status:** prototype  
**Design:** [`design/construction-os/intake-router`](https://github.com/justinyurasits/design/tree/main/construction-os/intake-router)

## Run it

Not yet. `classify.py` is not written. The API key is read from `ANTHROPIC_API_KEY`; copy `.env.example` to `.env` and fill it in. `.env` is never committed.

## Test it

No checks yet. Planned: a test that `prompts/spec_prompt.md` matches the design copy, and unit tests for the decision code.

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
