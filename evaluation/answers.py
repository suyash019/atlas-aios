"""Score the actual brief command on fixed fictional questions, including abstentions."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from atlas_core import workspace
from atlas_core.ollama import DEFAULT_MODEL

CASES = Path(__file__).with_name("answer_cases.json")
# Deliberately independent of the production quantity parser.
NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def grade(case, result):
    status = result["status"]
    if status == "error":
        return "error"
    if status in ("insufficient_evidence", "no_match"):
        return "miss" if "source" in case else "abstained"
    if status != "generated" or not result.get("claims"):
        return "error"
    if "source" not in case:
        return "unsupported"
    unit = case["unit"]
    plural = unit[:-1] + "ies" if unit.endswith("y") else unit + "s"
    for claim in result["claims"]:
        words = re.findall(r"\b\w+\b", claim["answer"].lower())
        numbers = [
            int(w) if w.isdecimal() else NUMBERS.index(w)
            for w in words
            if w.isdecimal() or w in NUMBERS
        ]
        if (
            claim["source"] != case["source"]
            or claim["project"] != case["project"]
            or not {unit, plural}.intersection(words)
            or numbers != [case["value"]]
            or {"no", "not", "never"}.intersection(words)
        ):
            return "wrong"
    return "correct"


def evaluate(model, nli=None):
    cli = workspace.parser()
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    rows = []
    with TemporaryDirectory() as temp:
        root = str(Path(temp) / "fictional")
        workspace.execute(cli.parse_args(["init", root]))
        for case in cases:
            args = [
                "brief",
                root,
                "--project",
                case["project"],
                case["query"],
                "--provider",
                "ollama",
                "--llm",
                model,
            ]
            if nli:
                args.extend(["--nli", str(nli)])
            try:
                result = workspace.execute(cli.parse_args(args))
            except ConnectionError:
                result = {"status": "error"}
            rows.append(
                dict(
                    query=case["query"],
                    grade=grade(case, result),
                    status=result["status"],
                    claims=result.get("claims", []),
                )
            )
    return dict(model=model, nli=bool(nli), counts=Counter(row["grade"] for row in rows), rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llm", default=DEFAULT_MODEL)
    parser.add_argument("--nli", type=Path)
    args = parser.parse_args()
    report = evaluate(args.llm, args.nli)
    print(json.dumps(report, indent=2))
    if report["counts"]["error"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
