# Does the generated answer match the source?

Retrieval can find the right note and generation can still attach the right
number to the wrong noun. In a live check, a note about nine bikes produced
an answer about nine docks. A separate question produced an inspection time
of nine hours ago. Neither fact appears in [the note](../atlas_core/data/vault/b09-daily.md).

## End-to-end results

The [16 questions](answer_cases.json) were fixed before this change. They
cover all four fictional projects, with eight answerable counts and eight
missing facts. Each row used the real workspace command, BM25 and local
Qwen2.5 1.5B through Ollama. The last row adds an optional local inference
model after the default checks.

| Version | Correct on supported / 8 | Wrong | Missed | Abstained on unsupported / 8 | Returned a claim without support | Errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier version `b32c612` | 6 | 1 | 1 | 2 | 5 | 1 |
| Default checks | 6 | 0 | 2 | 8 | 0 | 0 |
| Default checks plus entailment | 5 | 0 | 3 | 8 | 0 | 0 |

The earlier error was a numeric validation failure on an unsupported question.
The scorer treats an error separately from an abstention. For an answerable
question, every returned claim must have the expected project, source ID,
number and unit. A bare “two” fails when the label requires two readings.
For a missing fact, only `no_match` or `insufficient_evidence` counts as
an abstention. The scorer does not establish semantic correctness for
unrestricted answers. See [the grading code](answers.py).

The default checks missed the theater rider count and the number of merged
readings. Entailment also rejected the correct library departure count.
The extra check stays optional. These are small, synthetic regression cases.
They do not estimate general answer accuracy. The [retrieval evaluation](EVIDENCE.md)
measures a different stage of the pipeline.

## Reproduce the current runs

Use the [local generation setup](../docs/assistant.md#stream-an-answer-locally).
The benchmark sends fictional questions to the local Ollama process. It
prints the grade and cited claims for each case. The tests used Ollama
0.40.22, `qwen2.5:1.5b` (digest prefix `65ec06548149`) and temperature zero.
Outputs can vary across model builds and hardware.

```sh
python3 -B -m evaluation.answers
```

For the additional check, use a Python 3.12 environment with the
`semantic` extra installed. The setup command downloads the
[pinned DeBERTa classifier](https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall/tree/a150876415327c80daeff35ca6f68f5ed8cf5c24)
once and checks the [file digests](../atlas_core/data/nli.json).

```sh
lab=$(mktemp -d)
python3 -B -m atlas_core.workspace setup-nli "$lab/verifier"
HF_HUB_OFFLINE=1 python3 -B -m evaluation.answers --nli "$lab/verifier"
```

The [verifier](../atlas_core/nli.py) takes the exact quote as the premise and
the answer as the hypothesis. It requires an entailment score of at least
0.80. The cutoff is a conservative operating choice. The score is not
calibrated as a probability of truth. An uncertain claim cannot reach the output stream. Earlier
streamed claims remain provisional until the final response succeeds.
