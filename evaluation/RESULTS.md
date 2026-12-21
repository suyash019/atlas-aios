# Retrieval results

Run `python3 -m evaluation.evaluate` from the repository root to reproduce this file.
See [method and limits](../docs/retrieval.md) and [queries](queries.json).

| Policy | Recall@3 | MRR@3 | Correct empty results | Outside project |
| --- | ---: | ---: | ---: | ---: |
| previous | 86.25% | 0.846 | 3/8 | 0 |
| keyword | 90.00% | 0.825 | 3/8 | 0 |
| bm25 | 85.00% | 0.808 | 3/8 | 0 |
| weighted normalized | 87.50% | 0.863 | 4/8 | 0 |
| weighted no links | 88.75% | 0.863 | 7/8 | 0 |
| weighted full | 88.75% | 0.863 | 7/8 | 0 |
| bm25 normalized | 88.75% | 0.863 | 4/8 | 0 |
| bm25 no links | 88.75% | 0.863 | 7/8 | 0 |
| bm25 full | 90.00% | 0.863 | 7/8 | 0 |

## Current misses and partial matches

| Project | Question | Expected IDs | Returned IDs |
| --- | --- | --- | --- |
| Bike demand | What did the drivers know when the vans left? | weather | dispatch |
| Bike demand | What was the Lasso error on Sundays? | none | comparison, mae, dry |
| Vision lab | How do we prevent leakage between training and testing? | groups | none |
| Signal desk | How do we tell if a sensor is offline? | fresh | dedup, watermark, drift |
| Signal desk | How do we handle delayed data? | watermark | none |
