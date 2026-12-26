"""Prepares the search index ahead of time, so the app starts quickly.

    python build_index.py              embeddings only (a few minutes)
    python build_index.py --emotions   also scores every book's mood (longer)
"""
import argparse

from shelfsense.catalog import load_books
from shelfsense.recommender import Recommender

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--emotions", action="store_true")
args = parser.parse_args()

recommender = Recommender(load_books())
if args.emotions:
    total = len(recommender.books)
    for start in range(0, total, 100):
        recommender.tone_scores(list(range(start, min(start + 100, total))))
        print(f"Scored {min(start + 100, total):,} of {total:,}")
print("Ready. Run: python app.py")
