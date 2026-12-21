"""Optional CPU encoder. Only the explicit setup command downloads model data."""

import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from .store import digest
from .vault import regular

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MANIFEST = Path(__file__).parent / "data" / "model.json"
FILES = {row["file"]: row["sha256"] for row in json.loads(MANIFEST.read_text(encoding="utf-8"))}


def setup(folder, model=MODEL, revision=REVISION, files=FILES):
    folder.mkdir(mode=0o700)
    for name, expected in files.items():
        path = folder / name
        path.parent.mkdir(exist_ok=True)
        with urlopen(
            f"https://huggingface.co/{model}/resolve/{revision}/{name}", timeout=120
        ) as response:
            body = response.read()
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError(f"Unexpected model file: {name}")
        with path.open("xb") as fp:
            fp.write(body)


def verify(folder, files):
    if folder is None or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Supply a prepared local model directory")
    actual = {
        p.relative_to(folder).as_posix()
        for p in folder.rglob("*")
        if not p.is_dir() or p.is_symlink()
    }
    if actual != set(files):
        raise ValueError("Expected only the pinned model files")
    for name, expected in files.items():
        if hashlib.sha256(regular(folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError("Model revision mismatch")


class Encoder:
    def __init__(self, folder):
        verify(folder, FILES)
        try:
            import torch
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise ValueError("Install the semantic extra before requesting embeddings") from exc
        torch.set_num_threads(min(4, torch.get_num_threads()))
        self.model = SentenceTransformer(
            str(folder),
            device="cpu",
            local_files_only=True,
            trust_remote_code=False,
            model_kwargs={"use_safetensors": True},
        )

    def encode(self, texts):
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    def prepare(self, db, passages):
        """Store only fictional passage vectors. Queries are never written."""
        import numpy as np

        keys = {
            k: digest([MODEL, REVISION, "title-body-v1", k, text]) for k, text in passages.items()
        }
        rows = {}
        for k, key in keys.items():
            row = db.execute("SELECT data FROM vectors WHERE key=?", (key,)).fetchone()
            if row:
                rows[k] = np.frombuffer(row[0], dtype="<f4")
        missing = [k for k in keys if k not in rows]
        if missing:
            matrix = self.encode([passages[k] for k in missing])
            for k, v in zip(missing, matrix):
                rows[k] = v
                db.execute(
                    "INSERT OR REPLACE INTO vectors VALUES(?,?,?)",
                    (keys[k], k[0], v.astype("<f4").tobytes()),
                )
        ids = list(keys)
        vectors = np.stack([rows[k] for k in ids])

        def scores(query):
            return dict(zip(ids, map(float, vectors @ self.encode([query])[0])))

        return scores
