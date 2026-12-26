"""The two pretrained models. Each loads the first time it is needed."""
from functools import lru_cache

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMOTION_MODEL = "j-hartmann/emotion-english-distilroberta-base"


@lru_cache(maxsize=1)
def _encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def _classifier():
    from transformers import pipeline

    return pipeline("text-classification", model=EMOTION_MODEL, top_k=None)


def embed(texts, show_progress=False):
    """Returns one unit-length vector per text."""
    return _encoder().encode(
        list(texts), normalize_embeddings=True, batch_size=64,
        show_progress_bar=show_progress, convert_to_numpy=True,
    ).astype("float32")


def classify_emotions(sentences):
    """Returns a {label: score} dictionary for each sentence."""
    results = _classifier()(list(sentences), truncation=True, batch_size=16)
    return [{item["label"]: item["score"] for item in result} for result in results]
