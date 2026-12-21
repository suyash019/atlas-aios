# How Atlas selects evidence

[Run a search](../atlas_core/USAGE.md) · [See measured results](../evaluation/RESULTS.md) · [Ranking decision](decisions/001-ranking.md)

Try the same question with “rainy morning” and “rainy mornings”. The earlier
index dropped a key caveat from the plural query. The current engine retrieves
the [storm note](../app/workspace.mjs#L271-L275) for both forms. It quotes
the note verbatim, including the missing morning breakdown.

## From public data to a citation

1. The [exporter](../tools/export_notes.mjs) reads the public module and
   writes only note IDs, projects, titles, text and links. The engine never
   consults scripted questions, answers or reference lists.
2. The [loader](../atlas_core/corpus.py) validates the complete graph before
   the index selects a project. Each run rebuilds that project's postings
   in memory. A posting records how often a word occurs in each note.
3. [Normalization](../atlas_core/normalization.py) folds case and Unicode
   variants and skips filler words. It groups common English plural forms
   and some words ending in `-ful` only when the project vocabulary supports
   the alternative. This leaves many paraphrases unresolved.
4. The [index](../atlas_core/retrieval.py) scores distinct query terms against
   titles and bodies. A title match multiplies a term's contribution by 1.5.
   Ties resolve by stable note ID. Repeating a query word has no effect.
5. [Context selection](../atlas_core/context.py) keeps the best lexical match
   first. For other hits it multiplies direct neighbors' scores by 1.25
   and drops candidates below 25% of the best raw score. It skips repeated
   passages after folding whitespace and case. Different numbers remain distinct.
   It only follows one hop among already matched notes in the selected project.

If a query has three or more meaningful terms and several candidates each
match only one term, the engine returns no evidence. A single rare hit can
still be misleading. The engine cannot infer whether a source answers the
question. Inspect the unmatched terms, especially dates, locations and units.

If the top note exceeds the byte budget, the selection stays empty. Otherwise
a later oversized passage is skipped so a shorter one can still fit.
A project revision fingerprints the sorted note fields and links. It can flag
changed source text, titles, membership or links between runs. It does not
detect edits to an upstream workspace until the snapshot is refreshed.
The Node test checks that boundary.

## Scoring

For a term in `d` of `N` notes, the weighted method uses
`1 + ln((1 + N) / (1 + d))`. [BM25](../atlas_core/ranking.py) uses
`ln(1 + (N - d + 0.5) / (d + 0.5))` multiplied by
`f × (k1 + 1) / (f + k1 × (1 - b + b × L / avgL))`.
Here `f` counts occurrences in the note and `L` counts title and body tokens
after filtering. Atlas uses `k1 = 1.2` and `b = 0.75`. Extra mentions help
less with each repetition. Longer notes need more occurrences to earn the
same contribution.

## Reproduce the comparison

Run `python3 -B -m evaluation.evaluate` from the root. The [48 questions](../evaluation/queries.json)
cover four projects, with 40 answerable queries and eight missing-evidence
cases. Each row lists the category, query and expected source IDs. Multiple
IDs mean that all are useful. Labels express a judgment about which notes
matter. These are development cases used while choosing the method.
They do not estimate performance on new users or unseen workspaces.

| Report row | Method |
| --- | --- |
| previous | [Recorded output](../evaluation/previous.json) of commit `85ecc88` on the same queries before the ranking changes. |
| keyword | Count distinct literal matches. No title or link bonus. |
| bm25 | Literal BM25 with the same simple tokenization as keyword. Both controls take the first three hits. |
| normalized | Apply vocabulary normalization, title weighting and link promotion with a 40% floor and no weak-overlap check. |
| no links | Apply the current floor and overlap check with the link multiplier set to one. |
| full | Apply all selection rules. The default is BM25 full. |

The [scorer](../evaluation/metrics.py) computes Recall@3 by averaging the fraction of expected IDs
returned in the first three results. MRR@3 averages the reciprocal rank of
the first correct ID, assigning zero for misses. Both use only answerable
queries. Correct empty results count unsupported queries with no sources.
Outside project counts individual returned IDs in the wrong project.

The [CI workflow](../.github/workflows/ci.yml) verifies the report and checks
for out-of-project citations or degradation against the recorded baseline.
Review changed rankings and labels before regenerating the report with
`python3 -B -m evaluation.evaluate > evaluation/RESULTS.md`. Keep the original
comparison fixed when changing retrieval code. If changing the query set,
replay the previous commit against the revised questions as well.
