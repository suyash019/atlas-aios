# Review meeting notes across a project

This exercise runs entirely on a new copy of the fictional notes. It needs
Python 3.9 or later and no model. Start in the repository root and use one
shell throughout.

## Find a disagreement

```sh
lab=$(mktemp -d)
sample="$lab/fictional"
atlas_cli() { python3 -B -m atlas_core.workspace "$@"; }
atlas_cli init "$sample"
meeting_example() {
  python3 - "$sample" "$1" "$2" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1])
assert (root / ".atlas-synthetic").read_text() == "atlas-synthetic-v1\n"
assert sys.argv[2] in {"b01", "b02", "b03", "b04"}
note = root / "vault" / (sys.argv[2] + "-daily.md")
assert not note.is_symlink() and note.stat().st_nlink == 1
body, links = note.read_text(encoding="utf-8").split("## Related")
note.write_text(body + "## Meeting: Sensor check\n" + sys.argv[3] +
                "\n\n## Related" + links, encoding="utf-8")
PY
}
meeting_example b01 "We observed the beacon count is six. We propose a longer trial."
meeting_example b02 "Observation: The beacon count is six. We will check the antenna."
meeting_example b03 "We observed the beacon count is eight."
atlas_cli worker "$sample"
atlas_cli memory "$sample" --project "Bike demand"
```

Look for one group with a conflicting beacon count. The six-beacon statement
has two sources. Its duplicate does not get a second vote. The suggested
trial and the antenna commitment stay separate from the observations.
Inspect each source ID, date and character range against the parsed body.

## Correct the record and review it

```sh
meeting_example b04 "Correction: The beacon count is seven."
atlas_cli worker "$sample"
atlas_cli memory "$sample" --project "Bike demand" > "$lab/review.json"
cat "$lab/review.json"
```

The two earlier counts appear under `superseded`. The new observation is
still pending. After inspecting it, explicitly accept the summary for this
exercise.

```sh
revision=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["candidates"][0]["revision"])' < "$lab/review.json")
atlas_cli review-memory "$sample" --project "Bike demand" --write-project "Bike demand" \
  --expect-revision "$revision" --outcome accepted --reason "Checked the corrected count."
atlas_cli brief "$sample" --project "Bike demand" "beacon count"
atlas_cli memory "$sample" --project "Bike demand"
```

The briefing can now use the seven-beacon correction. The proposal and
commitment cannot approve a decision, create a task or trigger external
work. Choose `--outcome dismissed` to close an unwanted suggestion. Editing
a contributing statement changes its revision and triggers another review.

## How it works

The [extractor](../atlas_core/memory.py) recognizes short English sentences
under a `## Meeting: topic` heading. Place the section before `## Related`.
It understands explicit cues such as “We observed”, “We propose”, “We will”
and “Correction”. Quoted and fenced examples are skipped.

Grouping is by project and normalized topic. The extractor merges equivalent
wording after case and whitespace normalization. It checks simple field/value
statements such as “the count is six”. Only a later dated, explicit correction
can supersede prior observations of the same field. Disagreeing same-day
observations still require review. Free-form paraphrases, indirect promises
and arbitrary logical contradictions can escape these rules.

The worker derives the current queue from the indexed notes. Reviews are
stored as events. The CLI rejects stale revisions and refuses to accept a
group with unresolved conflicts. Search can inspect raw meeting notes.
Briefings use only reviewed, current observation or correction lines from
those notes. [Decision approval](assistant.md#review-a-new-topic) remains
a separate action.
