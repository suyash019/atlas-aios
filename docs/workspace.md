# Run the Python workspace

Start in the repository root with Python 3.9 or newer. The four projects,
300 notes and review events are fictional. The base commands work offline.
The [original 80-note search](../atlas_core/USAGE.md) still runs separately.

For local answer generation, custom decision topics and the refresh worker,
see [Run the Python assistant](assistant.md). The [evidence checks](../evaluation/EVIDENCE.md)
explain when a question is declined before generation.

## Follow one decision from evidence to action

Use one Bash shell for these examples. Each invocation reopens the workspace.
An installed package also exposes `atlas-workspace` in place of
`python3 -m atlas_core.workspace`.

```sh
scratch=$(mktemp -d)
sample="$scratch/pilot"
atlas_sample() { python3 -B -m atlas_core.workspace "$@"; }
bike_read() { atlas_sample "$1" "$sample" --project "Bike demand" "${@:2}"; }
bike_write() { bike_read "$1" --write-project "Bike demand" "${@:2}"; }

atlas_sample init "$sample"
bike_read search "What model is approved?"
bike_read brief "What model is approved?"
bike_read history
```

Search includes historical evidence. The briefing identifies **Lasso** and
cites `comparison`, which reports a validation error of 6.1 bikes per hour.
The event history determines the current choice. A note mentioning an
approval cannot change it on its own.

```sh
bike_write advance
bike_write advance --json > "$scratch/review.json"
cat "$scratch/review.json"
bike_read brief "What model is approved?"
bike_read tasks
```

The first step proposes a forecast switch. The second records the competing
approval in `b01-decision`. Read both passages in `evidence`. The briefing
returns `review_required`. Deployment waits for a decision and the timestamp
check. Unrelated work stays available. Leave the conflict open by stopping
here, or explicitly retain Lasso for this exercise.

```sh
review_field() {
  python3 -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1" < "$scratch/review.json"
}
bike_write resolve --conflict "$(review_field conflict)" \
  --expect-revision "$(review_field revision)" --winner comparison \
  --reason "The dispatch replay has yet to validate the switch."
task_revision=$(bike_read tasks --json | python3 -c '
import json,sys
print(next(t["revision"] for t in json.load(sys.stdin)["tasks"] if t["id"]=="b01-task"))')
bike_write complete --task b01-task --expect-revision "$task_revision"
bike_read tasks
bike_read brief "What model is approved?" --json > "$scratch/brief.json"
```

Look for `deploy` at 10:00 on the fictional Monday. The first 30 minutes
before a busy period cannot fit a 45-minute task. Each project gets a
separate example schedule with targets and deadlines. Nothing is booked.

## Invalidate the earlier briefing

This edit changes only the disposable copy. The last command should fail
with exit code 2. Inspect `bike_read history` for the new review.

```sh
previous=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["revision"])' < "$scratch/brief.json")
python3 - "$sample/vault/comparison.md" <<'PY'
from pathlib import Path
import sys
note = Path(sys.argv[1])
note.write_text(note.read_text(encoding="utf-8").replace("6.1", "6.0"), encoding="utf-8")
PY
atlas_sample sync "$sample"
bike_read replay "What model is approved?" --expect-revision "$previous" --json
```

A review cites the source versions it approves. A second writer using an old
revision is rejected inside the transaction. Deleting and restoring identical
text also requires review if the deletion was synced. `sync --rebuild` rebuilds
derived data and retains review and completion events.

## Compare projects, then narrow the scope

```sh
atlas_sample compare "$sample" --project "Vision lab" --project "Queue pilot" "threshold review budget"
atlas_sample brief "$sample" --project "Vision lab" "threshold review budget" --provider simulated
```

The comparison connects `threshold` to the cost of manual checks in `cost`.
The second command shows exactly what the simulated provider received.
Only Vision lab should appear. A named set limits ranking statistics,
embeddings, one-hop link promotion, citations and provider payloads. The
comparison reports missing projects when no eligible passage is returned.
A match can still be irrelevant. See the [measured failures](../evaluation/WORKSPACE_RESULTS.md).

`--provider auto --simulate-failure` returns a labeled local fallback.
An explicitly selected simulated provider reports failure instead. `--cancel`
skips the handoff. The recorder runs in memory. The optional Ollama provider runs separately.
These commands have no speech capture, external delivery or calendar integration.

## Inspect or edit the synthetic notes

`atlas_sample export "$scratch/reading-copy"` makes a separate Markdown
folder suitable for opening in Obsidian. Only the initialized copy under
`$sample/vault` is synchronized. Use fresh destinations outside the repo
and keep all edits fictional.

- [The manifest and parser](../atlas_core/vault.py) accept the 80 public
  IDs and 220 fixed Markdown filenames. Unlisted files and editor settings
  are ignored. Symlinks, ambiguous aliases and embeds are rejected.
- Each note starts with five single-line fields between `---` markers.
  Use `id`, `project`, `kind`, an ISO `date` and one `alias`. Follow with
  a level-one title, body and optional `## Related` links. IDs, titles and
  aliases resolve in a second pass. Try `[[v01-research|Glare]]`.
  Unknown targets appear in the sync report.
- [SQLite](../atlas_core/store.py) stores note versions, graph edges, passages,
  postings and any cached vectors. Sync validates the manifest, reindexes
  changed notes and updates edges in a single transaction. Citation offsets
  count characters in the parsed body, excluding the header and links.
- [The pilot](../atlas_core/decisions.py) supplies a scripted conflict in Bike
  demand. All four projects support custom decision topics. Only explicit
  actions can approve a choice.

## Try real local embeddings

Use Python 3.12 for this optional example. Package installation and the
explicit model download need network access. The default search uses BM25
even when the extra is installed.

```sh
python3.12 -m venv "$scratch/semantic"
"$scratch/semantic/bin/python" -m pip install '.[semantic]'
"$scratch/semantic/bin/atlas-workspace" setup-model "$scratch/minilm"
HF_HUB_OFFLINE=1 "$scratch/semantic/bin/atlas-workspace" search "$sample" \
  --project "Bike demand" "Which temperature probe should we keep?" \
  --method hybrid --model "$scratch/minilm"
```

The [encoder](../atlas_core/embeddings.py) verifies the pinned files, loads
MiniLM locally on CPU with remote code disabled and stores 384-dimensional
passage vectors in the workspace. Query text is never cached. Use
`--method semantic` for cosine ranking alone. A missing or modified model
fails explicitly. Inspect scores, character ranges, selection reasons and
scope revisions with `--json`.
