"""Rank eligible passages. The model never sees text from an excluded project."""

from dataclasses import replace

from .context import passage_key
from .evidence import rerank
from .retrieval import Index
from .store import snapshot


def rank_table(scores):
    return {k: i for i, k in enumerate(sorted(scores, key=lambda k: (-scores[k], k)), 1)}


class Search:
    """One read snapshot. Recreate after sync, review or a change in scope."""

    def __init__(self, db, scope, encoder=None):
        notes, self.revision = snapshot(db, scope)
        if not notes:
            raise ValueError("No notes in selected projects")
        self.scope = scope
        self.notes = {n.id: n for n in notes}
        self.passages = {}
        counts = {}
        documents = []
        self.keys = {}
        for n in notes:
            for start, body in db.execute(
                "SELECT start,body FROM passages WHERE note=? ORDER BY start", (n.id,)
            ):
                key = (n.id, start)
                handle = f"{n.id}@{start}"
                self.keys[handle] = key
                self.passages[key] = body
                counts[handle] = dict(
                    db.execute(
                        "SELECT term,count FROM postings WHERE note=? AND start=?", (n.id, start)
                    )
                )
                documents.append(replace(n, id=handle, project="selection", text=body))
        self.index = Index(documents, "selection", counts=counts)
        self.semantic = None
        if encoder is not None:
            self.semantic = encoder.prepare(
                db, {k: self.notes[k[0]].title + "\n" + v for k, v in self.passages.items()}
            )

    def rank(self, query, method="bm25", limit=3, max_bytes=1200, compare=False, *, guarded=True):
        if (
            method not in ("bm25", "semantic", "hybrid")
            or limit < 1
            or max_bytes < 1
            or not query.strip()
        ):
            raise ValueError("Invalid method, query or budget")
        if compare and limit < len(self.scope.projects):
            raise ValueError("Allow at least one citation per comparison project")
        if method != "bm25" and self.semantic is None:
            raise ValueError("An explicit semantic or hybrid query requires a local model")
        hits = self.index.search(query) if method != "semantic" else []
        if len(self.index.terms(query)) >= 3 and all(len(h.words) == 1 for h in hits):
            hits = []
        lexical = {self.keys[h.note.id]: h for h in hits}
        raw = {k: v.score for k, v in lexical.items()}
        cosine = self.semantic(query) if method != "bm25" else {}
        # Abstain on weak neighborhoods, then retain supporting candidates.
        cosine = {k: v for k, v in cosine.items() if k in self.passages}
        dense = {}
        if max(cosine.values(), default=0) >= 0.40:
            dense = {k: v for k, v in cosine.items() if v >= 0.25}
        if method == "hybrid":
            a, b = rank_table(raw), rank_table(dense)
            a, b = ({k: r for k, r in ranks.items() if r <= 10} for ranks in (a, b))
            scores = {
                k: sum(1 / (60 + table[k]) for table in (a, b) if k in table)
                for k in a.keys() | b.keys()
            }
        else:
            scores = raw if method == "bm25" else dense

        missing_field = None
        if guarded:
            scores, missing_field = rerank(self.index, query, self.passages, scores)
        ranked = list(rank_table(scores))
        primary = ranked[0] if ranked else None
        neighbors = self.notes[primary[0]].links if primary else ()

        def adjusted(k):
            return scores[k] * (1.25 if k[0] in neighbors else 1)

        if primary:
            ranked = [primary] + sorted(
                (k for k in ranked[1:] if adjusted(k) >= 0.25 * scores[primary]),
                key=lambda k: (-adjusted(k), k),
            )
        if compare:
            first = {}
            for k in ranked:
                first.setdefault(self.notes[k[0]].project, k)
            ranked = list(first.values()) + [k for k in ranked if k not in first.values()]
        sources = []
        seen = set()
        used = set()
        for k in ranked:
            if len(sources) >= limit:
                break
            key, start = k
            note = self.notes[key]
            text = self.passages[k]
            signature = passage_key(text)
            if key in used or signature in seen:
                continue
            size = len(text.encode("utf-8"))
            if size > max_bytes:
                if not sources:
                    break
                continue
            max_bytes -= size
            used.add(key)
            seen.add(signature)
            reasons = []
            if k in lexical:
                reasons.append("matched " + ", ".join(lexical[k].words))
            if k in dense:
                reasons.append(f"semantic similarity {dense[k]:.3f}")
            if key in neighbors and key != primary[0]:
                reasons.append("linked from " + primary[0])
            sources.append(
                dict(
                    id=key,
                    project=note.project,
                    title=note.title,
                    start=start,
                    end=start + len(text),
                    text=text,
                    reason=" · ".join(reasons),
                    score=round(scores[k], 6),
                )
            )
        missing = sorted(set(self.scope.projects) - {s["project"] for s in sources})
        status = "ok" if sources else ("budget_too_small" if ranked else "no_match")
        if missing_field:
            status = "insufficient_evidence"
        if compare and sources and missing:
            status = "incomplete_comparison"
        return dict(
            status=status,
            method=method,
            missing_field=missing_field,
            projects=list(self.scope.projects),
            revision=self.revision,
            missing_projects=missing,
            sources=sources,
        )
