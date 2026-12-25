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
and pass [checks on quantities, units and negation](../atlas_core/grounding.py). The CLI rechecks the workspace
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

For a second, local check, add `--nli` with a [prepared verifier directory](../evaluation/ANSWERS.md#reproduce-the-current-runs).
The model checks whether the quoted passage supports each answer before it
can be streamed. Low support returns `insufficient_evidence`. See the
[answer benchmark](../evaluation/ANSWERS.md) for misses and false claims.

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
from distinct sources block answers about that topic until review.
Atlas withholds the disputed records and directly linked evidence. It
requests review when the leading result depends on them or the question
mentions the topic or a competing choice. During the forecast dispute,
try asking how many bikes the west rack reported. The count remains available.
Topic words and one-hop links are conservative heuristics and can miss
indirect dependencies or block unrelated uses of the same words.
Use [the resolution example](workspace.md#follow-one-decision-from-evidence-to-action)
with the relevant project, `--topic exposure`, conflict ID, review `revision`,
winning source and a reason. Review and submission revisions serve different
purposes. A changed approved source requires review even after a restart.

## Look at a decision again

An approval can also record why the choice was made, what would change it and
a date to look at it again. All three are optional. This example holds a
threshold in the fictional Vision lab until June.

```sh
vision() { command=$1; shift; atlas_cli "$command" "$sample" --project "Vision lab" "$@"; }
version=$(vision history --topic threshold --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["decisions"][0]["write_revision"])')
vision decide --write-project "Vision lab" --topic threshold --expect-revision "$version" \
  --action approve --source v05-decision --choice "Hold the threshold fixed" \
  --reason "Reviewers cannot absorb more checks." \
  --would-change "Review capacity has been measured." \
  --on 2025-04-21 --look-again 2025-06-02
vision due --on 2025-06-01
vision due --on 2025-06-02 --json > "$lab/due.json"
cat "$lab/due.json"
```

The first list is empty. The second returns the decision with its reason and
`because` set to `date_arrived`. Atlas never reads the clock for this. `--on`
names the day, and the date to look again must be later than the day of the
decision. For today, use `--on "$(date +%F)"`.

If the choice is still true, keep it and set the next date. The command needs
the `write_revision` from the list you read.

```sh
version=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["due"][0]["write_revision"])' < "$lab/due.json")
vision keep --write-project "Vision lab" --topic threshold --expect-revision "$version" \
  --on 2025-06-02 --look-again 2025-09-01
vision due --on 2025-06-02
```

The list is empty again. The answer appears under `kept` in the history and
the approval stays as it was. `keep` also gives a first date to a decision
recorded without one. It cannot approve a proposal or settle a review.

The list shows one cause for each decision, in this order.

| Cause | Meaning | What to do |
| --- | --- | --- |
| `missing_source` | An approved note is gone. Nothing can be settled without it. | Restore the note, run `sync`, then `resolve`. |
| `conflict` | Approved choices disagree. | Choose one with `resolve`. |
| `evidence_changed` | An approved note was edited, or removed and restored. | Read it, then `resolve`. |
| `date_arrived` | The choice still stands and its date has come. The longest overdue is first. | `keep` it, or approve a different choice and `resolve` the conflict. |

The first three come first because Atlas has no current choice to offer until
they are settled. A date can be reached at the same time and is listed once
the review is done. Run `sync` after editing a note. Only the selected
projects are listed. A proposal can carry the same fields for whoever reviews
it, but its date does not count. The approval needs its own.

## Watch a disposable workspace

[Review a set of fictional meetings](memory-review.md) to see how duplicates,
explicit corrections and conflicting observations affect the review queue.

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
