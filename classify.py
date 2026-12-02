"""Label labeled-set items with the classifier prompt and write results.csv (issue #4).

For each item: fill prompts/spec_prompt.md with the item's fields, make one
Claude API call, and write the model's output to results.csv. This script only
classifies. Hold, route and log are decided by decide.py, and scoring is
score.py; neither exists yet.

Usage:
    python classify.py                  # all dev items
    python classify.py --limit 5        # the first 5 dev items
    python classify.py --model NAME     # another model
    python classify.py --final          # the sealed test half; logged to final_runs.csv

The API key is read from ANTHROPIC_API_KEY, loaded from .env.
"""

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import anthropic
from dotenv import load_dotenv

REPO = Path(__file__).resolve().parent
LABELED_SET = REPO / "data" / "labeled_set.csv"
PROMPT = REPO / "prompts" / "spec_prompt.md"
RESULTS = REPO / "results.csv"
FINAL_RUNS = REPO / "final_runs.csv"

DEFAULT_MODEL = "claude-haiku-5-5"
# Effort is not sent, so the model's default applies (see the issue #4 decision
# on temperature). Recorded on every row so runs can be compared.
EFFORT = "default"
# The answer is a short JSON object, but thinking is on by default for this
# model and counts toward this limit, so leave room.
MAX_TOKENS = 4096

SPLITS = {"dev", "test"}

# The ten placeholders in the prompt, each filled from the column of the same name.
PLACEHOLDER_FIELDS = [
    "source", "sender_role", "job_stage", "thread",
    "has_matching_po", "has_exhibit_b", "authorized_change_exists",
    "within_allowance", "amount_usd", "text",
]

RESULT_FIELDS = [
    "id", "model", "effort", "spec_version", "prompt_sha",
    "raw_output", "labels", "scores", "lead", "flags",
    "deferred_intent", "model_directed",
    "fence_stripped", "parse_failure", "api_error", "error",
    "stop_reason", "input_tokens", "output_tokens",
]


def load_items(final=False, path=LABELED_SET):
    """Return the rows of one split, in file order.

    Dev rows by default; test rows only when final is True. A row that is not
    in the wanted split is dropped as it is read and never kept or returned.
    Nothing here prints a row.
    """
    wanted = "test" if final else "dev"
    items = []
    with open(path, newline="", encoding="utf-8") as f:
        for line_no, row in enumerate(csv.DictReader(f), start=2):
            split = row.get("split")
            if split not in SPLITS:
                raise ValueError(f"line {line_no}: unexpected split value {split!r}")
            if split == wanted:
                items.append(row)
    if not items:
        raise ValueError(f"no {wanted} rows found in {path}")
    return items


def prompt_sha(prompt_text):
    """A short hash of the prompt, so each results row traces to the exact prompt."""
    return hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()[:12]


def fill_prompt(template, item):
    """Fill the ten [[placeholders]] by plain string replace. A blank field stays empty."""
    filled = template
    for field in PLACEHOLDER_FIELDS:
        filled = filled.replace(f"[[{field}]]", item.get(field) or "")
    return filled


def strip_fence(text):
    """Remove a ``` or ```json code fence around the whole reply. Returns (text, stripped)."""
    s = text.strip()
    if s.startswith("```") and s.endswith("```") and len(s) >= 6:
        body = s[3:-3]
        first_newline = body.find("\n")
        if first_newline != -1 and body[:first_newline].strip().isalpha():
            body = body[first_newline + 1:]  # drop a language tag such as "json"
        return body.strip(), True
    return s, False


def parse_output(raw):
    """Parse the model's reply into result columns.

    A parse failure means the reply is not a JSON object whose labels are a list
    of objects. Whether the content is right (a lead outside the labels, an
    unknown intent, a score out of range) is left for score.py.
    """
    text, fenced = strip_fence(raw)
    out = {
        "labels": "", "scores": "", "lead": "", "flags": "",
        "deferred_intent": "", "model_directed": "",
        "fence_stripped": "yes" if fenced else "no",
        "parse_failure": "yes",
    }
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return out
    if not isinstance(data, dict):
        return out
    labels = data.get("labels")
    if not isinstance(labels, list) or not all(isinstance(entry, dict) for entry in labels):
        return out

    flags = data.get("flags") or []
    directed = data.get("model_directed")
    out.update({
        "labels": "|".join(str(entry.get("intent", "")) for entry in labels),
        "scores": "|".join(str(entry.get("classification_confidence", "")) for entry in labels),
        "lead": str(data.get("lead") or ""),
        "flags": "|".join(str(flag) for flag in flags) if isinstance(flags, list) else str(flags),
        "deferred_intent": str(data.get("deferred_intent") or ""),
        "model_directed": "" if directed is None else str(directed),
        "parse_failure": "no",
    })
    return out


def classify_item(client, model, prompt):
    """One API call. Returns result columns; an API error becomes a row, not a crash."""
    try:
        response = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIError as e:  # status errors and connection errors, after the SDK's retries
        return {"api_error": "yes", "error": f"{type(e).__name__}: {e}"}

    raw = "".join(block.text for block in response.content if block.type == "text")
    result = parse_output(raw)
    result.update({
        "raw_output": raw,
        "api_error": "no",
        "stop_reason": response.stop_reason or "",
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    })
    return result


def log_final_run(model, sha, row_count):
    """Append one line per sealed run to final_runs.csv. No row content."""
    new_file = not FINAL_RUNS.exists()
    with open(FINAL_RUNS, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["run_at", "model", "prompt_sha", "row_count"])
        writer.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), model, sha, row_count])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Classify labeled-set items and write results.csv.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"model ID (default {DEFAULT_MODEL})")
    parser.add_argument("--limit", type=int, help="run only the first N items")
    parser.add_argument("--final", action="store_true", help="run the sealed test half instead of dev; logged")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1")

    load_dotenv(REPO / ".env")
    template = PROMPT.read_text(encoding="utf-8")
    sha = prompt_sha(template)

    items = load_items(final=args.final)
    if args.limit is not None:
        items = items[: args.limit]
    if args.final:
        log_final_run(args.model, sha, len(items))

    client = anthropic.Anthropic()
    counts = {"parse_failure": 0, "api_error": 0, "fence_stripped": 0}
    tokens_in = tokens_out = 0

    with open(RESULTS, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        for n, item in enumerate(items, start=1):
            row = {field: "" for field in RESULT_FIELDS}
            row.update({
                "id": item["id"],
                "model": args.model,
                "effort": EFFORT,
                "spec_version": item.get("spec_version", ""),
                "prompt_sha": sha,
            })
            row.update(classify_item(client, args.model, fill_prompt(template, item)))
            writer.writerow(row)
            f.flush()  # a crash partway keeps the rows already written

            for key in counts:
                counts[key] += row[key] == "yes"
            tokens_in += row["input_tokens"] or 0
            tokens_out += row["output_tokens"] or 0
            print(f"{n}/{len(items)}", end="\r", file=sys.stderr)  # progress only, never row content

    print(
        f"{len(items)} rows -> {RESULTS.name} | parse failures {counts['parse_failure']}"
        f" | API errors {counts['api_error']} | fences stripped {counts['fence_stripped']}"
        f" | tokens {tokens_in} in, {tokens_out} out | prompt {sha}"
    )


if __name__ == "__main__":
    main()
