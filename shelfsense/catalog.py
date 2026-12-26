"""Loads and cleans the book list. The rules come from the notebook's analysis."""
from pathlib import Path

import pandas as pd

BOOKS_CSV = Path(__file__).resolve().parent.parent / "books.csv"
MIN_WORDS = 25  # shorter descriptions say too little to search by meaning

SHELVES = ["Fiction", "Nonfiction", "Children's"]
FICTION = {"Fiction", "Comics & Graphic Novels", "Drama", "Poetry"}


def shelf_for(category):
    text = str(category).lower()
    if "juvenile" in text or "children" in text:
        return "Children's"
    if category in FICTION or any(word in text for word in (" fiction", "stories", "novel")):
        return "Fiction"
    return "Nonfiction" if pd.notna(category) else "Unknown"


def format_authors(value):
    if pd.isna(value):
        return "Unknown author"
    names = value.split(";")
    if len(names) > 2:
        return f"{', '.join(names[:-1])} and {names[-1]}"
    return " and ".join(names)


def load_books(path=BOOKS_CSV):
    books = pd.read_csv(path)
    books = books.dropna(subset=["title", "description"])
    books = books[books["description"].str.split().str.len() >= MIN_WORDS]
    # Keep the best-known edition of each book.
    books = (
        books.sort_values("ratings_count", ascending=False)
        .drop_duplicates(["title", "authors"]).sort_values("isbn13").reset_index(drop=True)
    )
    books["shelf"] = books["categories"].map(shelf_for)
    books["shelf"] = books["shelf"].fillna("Unknown")
    books["byline"] = books["authors"].map(format_authors)
    books["cover"] = books["thumbnail"].str.replace("http://", "https://", regex=False).fillna("")
    books["label"] = books["title"] + " · " + books["byline"]
    return books
