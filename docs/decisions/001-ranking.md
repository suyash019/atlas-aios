# Use project-scoped BM25 for the standalone engine

**Decision.** Use BM25 with word normalization and one-hop link promotion.
Keep the weighted method available for comparison. The scripted browser
experience remains independent.

**Evidence.** On the [48 development cases](../../evaluation/RESULTS.md),
the new default recovered 90% of the labeled sources on average, up from
86.25%. Correct empty responses rose from three to seven out of eight.
Literal keyword overlap tied on recall, but it returned passages for five
unsupported questions and ranked the first relevant passage lower on average.
Plain BM25 alone scored 85% recall. The gain depends on selection and
normalization as well as the scoring formula.

**Why retain links?** With links disabled, the rolling median note fell
below the cutoff for “median and median absolute deviation”. The graph
connects it to the deviation note. Promotion puts both sources in context.
That one partial match accounts for the 1.25 percentage point difference in
recall. It is weak evidence for any particular multiplier.

**Tradeoffs.** The mechanics query moved its target from first to second.
A question about Sunday errors still returns weekly scores. The word
“drivers” does not reliably lead to the dispatch policy. Broader semantic
matching would add dependencies and would need a separate test on fresh
paraphrases before we could judge the benefit.
