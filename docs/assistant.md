# Run the Python assistant

This is a separate command-line example over the same four fictional projects
as the [Python workspace](workspace.md). The browser walkthrough runs
independently. Start in the repository root with Python 3.9 or later and
use the same shell for the examples below.

```sh
lab=$(mktemp -d)
sample="$lab/fictional"
atlas_cli() { python3 -B -m atlas_core.workspace "$@"; }
atlas_cli init "$sample"
atlas_cli brief "$sample" --project "Bike demand" "How many bikes did the west rack report?"
atlas_cli brief "$sample" --project "Bike demand" "What did the west rack repair cost?"
```

The first question has a source for nine bikes. The second returns
`insufficient_evidence` because the repair price is absent. The
[evidence checks](../evaluation/EVIDENCE.md) run before any model call.

## Stream an answer locally

These steps are optional. Start a trusted local [Ollama](https://ollama.com/)
server with cloud features disabled. If you need a new server, run
`OLLAMA_NO_CLOUD=1 ollama serve` in another terminal. Download the example
model once with `ollama pull qwen2.5:1.5b` (about 986 MB).

```sh
atlas_cli brief "$sample" --project "Bike demand" "How many bikes did the west rack report?" \
  --provider ollama --llm qwen2.5:1.5b --stream --json
```

The [adapter](../atlas_core/ollama.py) checks for an installed GGUF model,
then calls the [streaming generation endpoint](https://docs.ollama.com/api/generate)
on the IPv4 loopback interface at port 11434. It uses no HTTP proxy, redirects
or automatic downloads. The local process receives the question, selected
excerpts and matching reviewed decisions. Only use fictional inputs. The
server controls its own logs and configuration.

Each complete claim must cite a selected source, quote its text verbatim
and pass a basic numeric cross-check. The CLI rechecks the workspace
revision before streaming each claim on stderr and before delivering the
final JSON on stdout. Treat streamed claims as provisional until the final
status is `generated`. These checks cannot prove that a paraphrase follows
from the quote. Inspect the citation before relying on an answer.

- Press Ctrl+C to cancel. The connection closes and the CLI exits with 130.
  Use `--cancel` to skip a request before dispatch.
- With `--provider ollama`, a missing model or invalid response is an error.
  Use `--provider auto --llm qwen2.5:1.5b` to allow a labeled local evidence
  fallback. With no provider flag, Atlas returns a local evidence list.
- Add `--method hybrid --model "$lab/minilm"` after preparing the
  [optional encoder](workspace.md#try-real-local-embeddings) at that path.
  Retrieval and generation are independent choices.

## Review a new topic

Decisions belong to one project and one topic. The example uses a camera
setting. Each submission needs the current `write_revision` for that project
and topic, including its source versions.

```sh
vision_history() {
  atlas_cli history "$sample" --project "Vision lab" --topic exposure --json
}
vision_submit() {
  version=$(vision_history | python3 -c 'import json,sys; print(json.load(sys.stdin)["decisions"][0]["write_revision"])')
  atlas_cli decide "$sample" --project "Vision lab" --write-project "Vision lab" \
    --topic exposure --expect-revision "$version" "$@"
}
vision_submit --action propose --source v02-daily --choice "Adjust exposure"
vision_submit --action approve --source v02-decision --choice "Freeze exposure during validation"
vision_history
```

To correct an earlier record, use `--action correct --replaces N` with its
event sequence, a source and the revised choice. A correction awaits explicit
approval. It leaves the original record in history. Different approved choices
from distinct sources block briefings in the affected project until review.
Use [the resolution example](workspace.md#follow-one-decision-from-evidence-to-action)
with the relevant project, `--topic exposure`, conflict ID, review `revision`,
winning source and a reason. Review and submission revisions serve different
purposes. A changed approved source requires review even after a restart.

## Watch a disposable workspace

```sh
atlas_cli worker "$sample"
atlas_cli runs "$sample"
```

Run `atlas_cli worker "$sample" --watch 30` in a dedicated shell to repeat
every 30 seconds. Stop with Ctrl+C. Add `--model "$lab/minilm"` to refresh
local embeddings. The worker covers the full initialized fictional manifest.
It does not scan other folders, send prompts, approve changes or install a
login service.

Edit the copy of `v02-decision.md` under `$sample/vault`, then run another
cycle. Check the review queue and the counts for changed notes and vectors.
An edited decision note can prompt a proposal. A change to approved evidence
requires a new review. The queue is recomputed from current records.

[Each cycle](../atlas_core/worker.py) journals a pending run, then updates
the index, vector cache and completion record in a SQLite transaction. If a
process stops midway, SQLite discards incomplete changes. The next cycle
marks pending work interrupted and reads the latest files again. The last
20 run summaries contain counts, timestamps and failure types. They exclude
questions, note bodies and raw error messages.
