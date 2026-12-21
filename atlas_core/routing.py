"""Local routing with an inspectable simulation boundary. No network calls."""

from .decisions import PILOT, STEPS, TOPIC, history, topics
from .grounding import supports_request
from .memory import approved_passages
from .normalization import tokens
from .store import require_fresh, snapshot
from .tasks import schedule


class Recorder:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def send(self, payload):
        self.calls.append(payload)
        if self.fail:
            raise ConnectionError("Simulated provider unavailable")
        return {"received": payload}


def review_boundary(states, notes, result, question):
    """Filter disputed evidence even when a different topic leads the ranking."""
    blocked = set()
    relevant = []
    words = set(tokens(question))
    hits = [item["id"] for item in result["sources"]]
    for state in states:
        if state["status"] not in ("conflict", "needs_review", "missing_source"):
            continue
        direct = set(state["choices"])
        direct.update(e["source"] for e in state["events"] if "source" in e)
        related = {
            n.id for n in notes if n.project == state["project"] and direct.intersection(n.links)
        }
        blocked.update(direct | related)
        topic = set(tokens(state["topic"]))
        choices = {word for e in state["events"] if "choice" in e for word in tokens(e["choice"])}
        # A low-ranked disputed hit is removed without suppressing a
        # supported primary result on a different subject.
        if (
            (hits and hits[0] in direct | related)
            or words.intersection(topic | choices)
            or (not question and direct.intersection(hits))
        ):
            relevant.append(
                dict(project=state["project"], topic=state["topic"], status=state["status"])
            )
    return blocked, relevant


def route(
    db,
    root,
    scope,
    operation,
    *,
    result=None,
    provider=None,
    mode="auto",
    cancel=False,
    topic=None,
    question="",
):
    if cancel:
        return {"status": "canceled"}
    if topic is not None and operation != "review":
        raise ValueError("Topic filtering is only available for history")
    require_fresh(db, root, scope)
    states = [
        history(db, p, t)
        for p in scope.projects
        for t in ([topic] if topic else topics(db, p) or [TOPIC])
    ]
    if operation == "review":
        return {"decisions": states}
    if operation == "tasks":
        return {"tasks": [t for p in scope.projects for t in schedule(db, p)]}
    if operation not in ("brief", "search", "replay") or mode not in ("auto", "local", "simulated"):
        raise ValueError("Invalid route")
    notes, revision = snapshot(db, scope)
    by_id = {n.id: n for n in notes}
    if result["projects"] != list(scope.projects) or result["revision"] != revision:
        raise ValueError("Stale or out-of-scope evidence")
    if operation == "search":
        return result
    blocked, relevant = review_boundary(states, notes, result, question)
    if relevant:
        return {"status": "review_required", "reviews": relevant}
    if result["status"] != "ok":
        reply = {"status": result["status"]}
        if result.get("missing_field"):
            reply["missing_field"] = result["missing_field"]
        return reply
    # Search may surface historical material. A briefing may not present
    # a competing or not-yet-approved sign-off as the active decision.
    excluded = blocked.copy()
    for state in states:
        excluded.update(k for k in state["choices"] if k != state["source"])
        excluded.update(
            e["source"]
            for e in state["events"]
            if e["action"] in ("propose", "correct") and e["source"] != state["source"]
        )
        if state["project"] == PILOT and state["topic"] == TOPIC:
            excluded.update(
                k for action, k, _ in STEPS if action == "approve" and k != state["source"]
            )
    meeting = {k: ranges for p in scope.projects for k, ranges in approved_passages(db, p).items()}
    permitted = []
    rejected = False
    for item in result["sources"]:
        n = by_id.get(item["id"])
        if (
            not n
            or item["project"] != n.project
            or not 0 <= item["start"] < item["end"] <= len(n.text)
            or n.text[item["start"] : item["end"]] != item["text"]
        ):
            raise ValueError("Invalid citation")
        if n.id in excluded:
            continue
        if n.id in meeting:
            # Never include adjacent unreviewed lines from the same retrieved chunk.
            ranges = sorted(
                meeting[n.id],
                key=lambda pair: (
                    -len(set(tokens(question)) & set(tokens(n.text[pair[0] : pair[1]])))
                ),
            )
            for start, end in ranges:
                if (
                    item["start"] <= start < end <= item["end"]
                    and (not question or set(tokens(question)) & set(tokens(n.text[start:end])))
                    and supports_request(question, n.text[start:end])
                ):
                    permitted.append(
                        dict(project=n.project, id=n.id, title=n.title, text=n.text[start:end])
                    )
                    break
            else:
                rejected = True
            continue
        if not supports_request(question, item["text"]):
            rejected = True
            continue
        permitted.append(dict(project=n.project, id=n.id, title=n.title, text=item["text"]))
    if not permitted:
        return {"status": "insufficient_evidence" if rejected else "no_match"}
    payload = {
        "sources": permitted,
        "decisions": [
            dict(project=s["project"], decision=s["current"], source=s["source"])
            for s in states
            if s["current"] and any(n["id"] == s["source"] for n in permitted)
        ],
    }
    if mode == "local":
        return {"status": "local", "brief": payload}
    if provider is None:
        raise ValueError("Missing test provider")
    try:
        return {"status": "simulated", **provider.send(payload)}
    except ConnectionError:
        if mode == "simulated":
            raise
        return {"status": "local_fallback", "brief": payload}
