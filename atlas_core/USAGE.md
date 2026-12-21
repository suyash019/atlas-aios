# Search the fictional Atlas workspace

Run from the repository root with Python 3.9 or later. The command needs only
the standard library and the bundled [80 notes](data/notes.json). It runs
offline, independently of the browser walkthrough.

```sh
python3 -m atlas_core --project "Bike demand" "rain forecast at dispatch"
```

Look for `[weather]` first. It explains what the team knew at dispatch.
The linked `[switchtest]` passage proposes an experiment. Its recommendation
to count false alarms and missed showers gives you a way to check the rule.
You can trace each result by its ID in the snapshot.

Try a question with a missing measurement.

```sh
python3 -m atlas_core --project "Bike demand" "morning errors"
```

The `[sample]` note says that morning errors have not been scored separately.
Each excerpt preserves the full note, including caveats. A search result shows
evidence for you to read. The engine cannot tell whether a passage answers
every part of a question. A query with no matching words returns no sources.

## Check the project boundary

```sh
python3 -m atlas_core --project "Vision lab" "threshold review budget"
python3 -m atlas_core --project "Queue pilot" "review budget"
python3 -m atlas_core --project "Signal desk" "missing hour zero coverage"
```

The first two projects share a link between `threshold` and `cost`. Only
Queue pilot can return `cost`. Each project has its own vocabulary and word
counts, so edits in another project cannot change its ranking.

## How selection works

1. [Load the snapshot](corpus.py). Validate IDs and links across all four
   projects, then restrict the index to the selected project.
2. [Rank notes](retrieval.py). Match distinct words after case folding and
   dropping common filler words. In a project with N notes, a word found in
   d notes contributes `1 + ln((N + 1) / (d + 1))`. Multiply that contribution
   by 1.5 for a title match. Repetition gives no extra weight. Break ties
   by note ID.
3. [Assemble context](context.py). Keep the best hit first. Discard candidates
   below 40% of its score. Give direct neighbors a 25% ranking boost among
   the remaining matches. Skip identical passages and stop at three sources.
   Each entry shows the words and any link that helped select it.

The weights are heuristics. Exact word matching can miss paraphrases or
different word forms. The command lists query words missing from the selected
titles and passages. It never reads the demo's scripted answers or citations.

## Verify or refresh the data

```sh
python3 -B -m unittest discover -s tests
node --test tests/*.mjs
```

The [Python tests](../tests/test_core.py) change and remove evidence in
memory and check how citations change. The [snapshot test](../tests/export.test.mjs)
checks every field against the public workspace. Node.js 20 or later is
needed only for JavaScript tests and refreshing the snapshot.

If the [fictional notes](../app/workspace.mjs) change, rebuild from the
repository root and run both suites again.

```sh
node tools/export_notes.mjs > atlas_core/data/notes.json
```
