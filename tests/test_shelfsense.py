"""Uses simple stand-ins for the two models, so nothing is downloaded."""
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import app
from shelfsense import models
from shelfsense.catalog import format_authors, load_books, shelf_for
from shelfsense.recommender import Recommender

WORDS = ["whale", "murder", "garden", "war", "magic", "space", "love", "history"]


def fake_embed(texts, show_progress=False):
    vectors = np.array([[t.lower().count(w) for w in WORDS] + [0.1] for t in texts], dtype="float32")
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def fake_emotions(sentences):
    base = {"joy": 0.1, "surprise": 0.1, "neutral": 0.9, "anger": 0.1, "disgust": 0.1, "fear": 0.1}
    return [{**base, "sadness": 0.95 if "death" in s.lower() else 0.05} for s in sentences]


class ShelfSenseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name, fake in (("embed", fake_embed), ("classify_emotions", fake_emotions)):
            patcher = patch.object(models, name, fake)
            patcher.start()
            cls.addClassCleanup(patcher.stop)
        cls.cache = tempfile.mkdtemp()
        cls.books = load_books()
        cls.recommender = Recommender(cls.books, cls.cache)

    def test_results_are_ordered_by_match(self):
        found = self.recommender.recommend("whale whale")
        self.assertTrue(found["match"].is_monotonic_decreasing)
        self.assertIn("whale", found.iloc[0]["description"].lower())

    def test_a_small_shelf_still_fills_the_page(self):
        found = self.recommender.recommend("murder", shelf="Children's")
        self.assertEqual((len(found), set(found["shelf"])), (12, {"Children's"}))

    def test_sad_means_sadness(self):
        found = self.recommender.recommend("love", tone="Sad")
        self.assertIn("death", found.iloc[0]["description"].lower())
        saved = Recommender(self.books, self.cache).emotions[str(found.iloc[0]["isbn13"])]
        self.assertEqual((saved["sadness"], saved["neutral"], saved["surprise"]), (0.95, 0.9, 0.1))

    def test_liked_books_change_results_and_are_not_repeated(self):
        plain = self.recommender.recommend("love")
        liked = [int(self.recommender.recommend("war").index[0])]
        nudged = self.recommender.recommend("love", liked=liked)
        self.assertNotEqual(plain.index.tolist(), nudged.index.tolist())
        self.assertNotIn(liked[0], nudged.index)
        self.assertEqual(len(self.recommender.recommend("", liked=liked)), 12)
        self.assertEqual(len(self.recommender.recommend(" ")), 0)

    def test_catalog(self):
        self.assertGreater(len(self.books), 5000)
        self.assertFalse(self.books.duplicated(["title", "authors"]).any())
        self.assertEqual(shelf_for("Juvenile Fiction"), "Children's")
        self.assertEqual(shelf_for("Science fiction"), "Fiction")
        self.assertEqual(shelf_for("History"), "Nonfiction")
        self.assertEqual(format_authors("A;B;C"), "A, B and C")

    def test_page_builds_and_text_is_escaped(self):
        app.build_app(self.recommender)
        book = self.books.head(1).assign(title="<script>x</script>")
        self.assertNotIn("<script>", app.book_card(next(book.itertuples())))


if __name__ == "__main__":
    unittest.main()
