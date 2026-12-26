import hashlib
import json
import re
from pathlib import Path
from threading import Lock

import faiss
import numpy as np

from shelfsense import models

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"

# What the reader picks -> the emotion the classifier reports.
TONES = {"Happy": "joy", "Sad": "sadness", "Suspenseful": "fear", "Surprising": "surprise", "Angry": "anger"}
EMOTIONS = ["anger", "disgust", "fear", "joy", "neutral", "sadness", "surprise"]

CANDIDATES = 30         # books checked for tone
MAX_SENTENCES = 6       # per description, to keep that quick
TASTE_WEIGHT = 0.35     # how far liked books pull the search


def split_sentences(text):
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 3]
    return sentences[:MAX_SENTENCES] or [text]


def unit(vector):
    return vector / (np.linalg.norm(vector) or 1)


class Recommender:
    def __init__(self, books, cache_dir=CACHE_DIR):
        self.books = books
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.vectors = self._load_vectors()
        self.index = faiss.IndexFlatIP(self.vectors.shape[1])
        self.index.add(self.vectors)
        self.emotion_file = self.cache_dir / "emotions.json"
        self.emotions = json.loads(self.emotion_file.read_text()) if self.emotion_file.exists() else {}
        self.lock = Lock()

    def _load_vectors(self):
        # The name changes with the text, so an edited book list is re-indexed.
        digest = hashlib.sha256("\n".join(self.books["description"]).encode()).hexdigest()[:12]
        path = self.cache_dir / f"embeddings-{digest}.npy"
        if path.exists():
            return np.load(path).astype("float32")
        print(f"Indexing {len(self.books):,} books. This happens once and takes a few minutes.")
        vectors = models.embed(self.books["description"], show_progress=True)
        np.save(path, vectors.astype("float16"))
        return vectors

    def tone_scores(self, positions):
        """The strongest score each emotion reaches in any sentence of the description."""
        ids = {position: str(self.books["isbn13"].iat[position]) for position in positions}
        with self.lock:
            missing = [p for p in positions if ids[p] not in self.emotions]
            if missing:
                groups = [split_sentences(self.books["description"].iat[p]) for p in missing]
                results = iter(models.classify_emotions([s for group in groups for s in group]))
                for position, group in zip(missing, groups):
                    scored = [next(results) for _ in group]
                    # Looked up by name. Relying on list order once swapped
                    # sadness, surprise and neutral.
                    self.emotions[ids[position]] = {
                        e: round(max(s[e] for s in scored), 4) for e in EMOTIONS
                    }
                self.emotion_file.write_text(json.dumps(self.emotions))
            return {p: self.emotions[ids[p]] for p in positions}

    def recommend(self, query="", shelf=None, tone=None, liked=(), limit=12):
        """liked is a list of row positions of books the reader enjoyed."""
        parts = []
        if query.strip():
            parts.append(models.embed([query.strip()])[0])
        if liked:
            taste = unit(self.vectors[list(liked)].mean(axis=0))
            parts.append(taste * (TASTE_WEIGHT if parts else 1))
        if not parts:
            return self.books.head(0)

        target = unit(np.sum(parts, axis=0)).astype("float32").reshape(1, -1)
        # Search everything, then filter. Filtering a short list first can leave
        # nothing on a small shelf.
        scores, order = self.index.search(target, len(self.books))
        keep = [
            (int(p), float(s)) for s, p in zip(scores[0], order[0])
            if p not in liked and (not shelf or self.books["shelf"].iat[int(p)] == shelf)
        ]
        if tone:
            keep = keep[:max(CANDIDATES, limit)]
            emotions = self.tone_scores([p for p, _ in keep])
            best, worst = keep[0][1], keep[-1][1]
            spread = (best - worst) or 1
            # Half how well it matches, half how strongly it has the tone.
            keep.sort(key=lambda item: -(
                (item[1] - worst) / spread + emotions[item[0]][TONES[tone]]
            ))
        keep = keep[:limit]
        result = self.books.iloc[[p for p, _ in keep]].copy()
        result["match"] = [s for _, s in keep]
        return result
