# Search the fictional Atlas workspace

Run from the repository root with Python 3.9 or later. The command uses the
standard library and [80 public notes](data/notes.json). It runs offline and
independently of the browser walkthrough.

```sh
python3 -m atlas_core --project "Bike demand" "rain forecast at dispatch"
python3 -m atlas_core --project "Bike demand" "rainy mornings" --json
```

In the first result, `weather` explains what the team knew at dispatch.
The linked `switchtest` proposes an experiment. In the second search, look
for `sample`. It says mornings have never been scored separately. The search
preserves the whole passage so a reader can see that caveat.

For the separate 300-note workspace, follow the [Python walkthrough](../docs/workspace.md).
It covers conflict review, dependent tasks, multi-project evidence and optional
local embeddings. See the [retrieval comparison](../evaluation/WORKSPACE_RESULTS.md)
for measured results and failure cases.

[Run the assistant](../docs/assistant.md) to stream cited answers from a local
model, review decisions in any fictional project and watch for changed evidence.

Follow the [meeting review](../docs/memory-review.md) or inspect the
[generated-answer evaluation](../evaluation/ANSWERS.md).

## Inspect a selection

```sh
python3 -m atlas_core --project "Vision lab" "threshold review budget"
python3 -m atlas_core --project "Queue pilot" "review budget"
python3 -m atlas_core --project "Signal desk" "missing hour zero coverage" --limit 2 --max-bytes 450
```

Vision lab and Queue pilot share an edge between `threshold` and `cost`.
Only Queue pilot can return `cost`. A link can promote a match within the
project. It cannot bring an unrelated passage into the candidate list.

| Option | Effect |
| --- | --- |
| `--method bm25` | Default. Accounts for word rarity, repetition and passage length. |
| `--method weighted` | Compare a simpler score that counts each matched word once. |
| `--limit N` | Return up to N sources. Defaults to three. |
| `--max-bytes N` | Cap the combined UTF-8 size of quoted bodies. Titles and metadata are outside the budget. By default there is no byte limit. |
| `--json` | Print the project revision, method, status, unmatched terms and ranked sources. |
| `--expect-revision HASH` | Use a revision from an earlier JSON response. Exit with code 2 before emitting evidence if the source data has changed. |

Each JSON source includes a stable ID, title, full text, raw lexical score,
normalized matches, title terms, link origin and human-readable reason. Link
promotion happens after scoring, so scores can appear out of order.
The score measures relevance within this query and project. It is not a probability.

A valid query exits with code 0. The JSON status is `ok`, `no_match`, or
`budget_too_small` when the best passage cannot fit. Invalid input exits
with code 2. A result can still miss an important qualifier. For example,
weekly Lasso errors do not establish errors on Sundays.

## Verify the results

```sh
python3 -B -m unittest discover -s tests
python3 -B -m evaluation.evaluate --check
node --test tests/*.mjs
```

See the [retrieval design](../docs/retrieval.md), [comparison and failure cases](../evaluation/RESULTS.md)
and [source change tests](../tests/test_retrieval.py). For an optional local
installation, run `python3 -m pip install .` in a virtual environment.
The installed command is `atlas-search`. Building the package requires setuptools.

The [export check](../tests/export.test.mjs) compares every field with the
public workspace. Node.js 20 or later is needed for JavaScript tests and
refreshing the snapshot. If the [fictional notes](../app/workspace.mjs)
change, rebuild from the repository root and run the checks again.

```sh
node tools/export_notes.mjs > atlas_core/data/notes.json
```
