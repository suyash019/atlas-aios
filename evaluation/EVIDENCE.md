# Does the evidence answer the question?

A rack count does not establish a repair price. The
[workspace ranker](../atlas_core/search.py) now checks whether a candidate
passage contains the kind of fact being requested. The browser demo and
the original 80-note engine are independent.

## Measured results

The table shows mean Recall@3 over answerable questions and correct empty
results over the eight unsupported questions in each split. The arrows
compare the [original ranker](WORKSPACE_RESULTS.md) with the current one.
Every method used the same 300 notes, scopes and citation limits. No
out-of-scope citations were returned.

| Split | Method | Recall@3 | Correct empty results |
| --- | --- | ---: | ---: |
| Development (32) | BM25 | 66.67% → 66.67% | 6 → 8 |
| Development | MiniLM | 72.92% → 75.00% | 6 → 7 |
| Development | Hybrid | 75.00% → 70.83% | 5 → 7 |
| Earlier test (48) | BM25 | 56.25% → 56.25% | 2 → 8 |
| Earlier test | MiniLM | 70.00% → 76.25% | 4 → 8 |
| Earlier test | Hybrid | 71.25% → 71.25% | 2 → 8 |
| Paired questions (16) | All three | 100% → 100% | 0 → 8 |

The earlier test failures informed this work. Those questions now measure
regressions. The [16 paired questions](evidence_cases.json) were written
before adding the checks and exercised during development. They cover eight
subjects, each with a supported and an unsupported request. None of these
results estimates general accuracy on unfamiliar data or scores generated
answers.

## What changed and where it fails

[The evidence filter](../atlas_core/evidence.py) recognizes a small set of
English requests for amounts, distances, identifiers and other attributes.
It checks the passage body for a compatible value and prefers stronger term
overlap. It handles separately phrased subquestions and gives up to a 20%
score boost for literal coverage. An absent value can stop the request
before a model sees the question.

- In Bike demand, the earlier model could cite both nine bikes and a van's
  twelve racks for a question about the west rack. The current ranking
  selects the nine-bike observation and declines the missing repair price.
- In the development set, hybrid ranking displaced the labeled experiment
  for measuring work time without the customer delay. A question about who
  built a gateway still retrieved unrelated evidence in both embedding modes.
- On the earlier test, hybrid comparison coverage remained at two of four
  and MRR@3 slipped from 0.713 to 0.700. Lexical coverage can penalize a
  correct paraphrase. Units, unusual wording and multiple values in one
  passage can still cause mistakes.

## Reproduce

From the repository root, compare the frozen ranking with the default
workspace behavior. The evaluation CLI retains the original method unless
`--guarded` is set. The workspace CLI uses the new checks automatically.

```sh
for split in dev test pairs; do
  python3 -B -m evaluation.workspace --split "$split"
  python3 -B -m evaluation.workspace --split "$split" --guarded
done
```

Add `--model` with the [prepared MiniLM directory](../docs/workspace.md#try-real-local-embeddings)
to both commands to run all three methods. The JSON includes every source ID
and expected label. `--check` verifies the original dev and test rankings.
[The operations tests](../tests/test_operations.py) exercise the paired
cases and add a fictional price to verify that the same question can then
be answered.
