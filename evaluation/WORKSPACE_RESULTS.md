# Retrieval over 300 fictional notes

Hybrid search retrieved more labeled evidence overall. It also missed one
comparison that BM25 got right, and returned matches on six of eight
unsupported questions. BM25 remains the default. Treat the output as
passages for inspection. The [review workflow](../docs/workspace.md)
checks decisions separately.

## Results

Each split has eight unsupported questions and four comparisons. Recall@3
is the mean fraction of labeled IDs found per answerable question. MRR@3
uses the first labeled hit, scoring a miss as zero. A complete comparison
requires a labeled hit for every named project. Empty counts correct
abstentions. The run stops on a citation outside the selected projects.

| Split | Method | Recall@3 | MRR@3 | Empty | Complete | Outside scope | Median / p95 (ms) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development (32) | BM25 | 66.67% | 0.590 | 6/8 | 1/4 | 0 | 0.075 / 0.181 |
| Development | MiniLM | 72.92% | 0.618 | 6/8 | 2/4 | 0 | 4.235 / 4.509 |
| Development | Hybrid | 75.00% | 0.625 | 5/8 | 2/4 | 0 | 4.252 / 4.446 |
| Reserved (48) | BM25 | 56.25% | 0.575 | 2/8 | 3/4 | 0 | 0.075 / 0.145 |
| Reserved | MiniLM | 70.00% | 0.696 | 4/8 | 2/4 | 0 | 4.281 / 4.461 |
| Reserved | Hybrid | 71.25% | 0.713 | 2/8 | 2/4 | 0 | 4.293 / 4.470 |

The [questions and labels](workspace_queries.json) were fixed before
calibrating on the development split. The reserved set has 40 answerable
questions. These are small synthetic samples from the same projects.
Some comparisons reuse concepts across splits. Other useful passages
might be missing from the labels. The [original benchmark](RESULTS.md)
uses a different corpus and questions, so its scores are separate.

## What changed for individual questions?

- **Which temperature probe should we keep?** BM25 returned nothing.
  Hybrid ranked [the sheltered probe decision](../atlas_core/data/vault/b07-decision.md)
  first despite the difference in wording.
- **Compare zero rentals during lock outages and flat readings during lost
  connections.** BM25 found both `b09-research` and `s01-research`.
  Hybrid replaced the latter with `fresh`. Both projects appeared but
  the second labeled source was missing.
- **What did the west rack repair cost?** Both BM25 and hybrid ranked
  `b09-daily` first. The rack is relevant, but the price is absent.
  Matching the topic alone cannot establish support for a specific claim.

## How the experiment works

[The ranker](../atlas_core/search.py) restricts the corpus before scoring.
For queries with at least three normalized terms, BM25 abstains if no
passage matches more than one. MiniLM needs a top cosine of at least
0.40 before retaining candidates scoring 0.25 or higher. Hybrid sums
`1 / (60 + rank)` for each top-ten list containing the passage. Ties use
source ID and character offset.

All methods keep the leading passage and give direct neighbors a 25%
boost for the remaining slots. Candidates below a quarter of the leading
score after promotion drop out. Comparisons prefer one candidate per
project. Each method returns at most three distinct sources and 1,200
UTF-8 bytes of complete excerpts.

The measured run used Python 3.12.16 on macOS arm64, up to four CPU
threads, sentence-transformers 5.7.0, torch 2.16.0, transformers 5.27.1
and NumPy 2.5.5. The [pinned MiniLM revision](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41)
uses 384-dimensional vectors. The separate setup command took 35.8 s to
download and verify about 87 MiB on this connection. On the reserved run,
loading the local model took 3.67 s, preparing the Markdown and SQLite
workspace took 0.085 s and building the scoped indexes including embeddings
took 0.428 s. These are single-run observations. Query times cover ranking,
query embedding when applicable and excerpt selection on prepared indexes.
They exclude CLI startup, file checks, index construction and model loading.

## Reproduce

Run from the repository root. The [baseline](workspace_baseline.json) pins
the full corpus revision, split labels and ordered BM25 IDs. The JSON
reports contain individual rankings, expected IDs and timings. Without a
model the report marks semantic evaluation as skipped.

```sh
python3 -B -m evaluation.workspace --split dev --check
python3 -B -m evaluation.workspace --split test --check
```

After [preparing the optional model](../docs/workspace.md#try-real-local-embeddings)
in the same shell, run both splits with network access disabled for the model loader.

```sh
for split in dev test; do
  HF_HUB_OFFLINE=1 "$scratch/semantic/bin/python" -B -m evaluation.workspace \
    --split "$split" --check --model "$scratch/minilm"
done
```

The check enforces the lexical baseline, source boundaries and citation
limits. Semantic scores are observations and can vary by runtime.
The optional CI job runs only on manual dispatch.
