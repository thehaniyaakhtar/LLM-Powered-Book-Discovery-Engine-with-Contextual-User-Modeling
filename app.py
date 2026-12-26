"""ShelfSense: describe the book you want and get suggestions by meaning and mood."""
from html import escape

import gradio as gr

from shelfsense.catalog import SHELVES, load_books
from shelfsense.recommender import TONES, Recommender

CSS = """
.gradio-container { max-width: 1120px !important; margin: 0 auto !important; }
.books { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap: 28px 32px; }
.book { display: grid; grid-template-columns: 96px minmax(0, 1fr); gap: 16px; }
.cover { width: 96px; aspect-ratio: 2 / 3; border-radius: 4px; background: #e4d9c5; overflow: hidden; }
.cover img { width: 100%; height: 100%; object-fit: cover; display: block; }
.book h3 { margin: 0; font-size: 17px; line-height: 1.3; }
.book p { margin: 4px 0 0; }
.byline, .facts { opacity: .75; font-size: 14px; }
.book details { margin-top: 6px; font-size: 14px; }
.book summary { cursor: pointer; }
.empty { padding: 32px 0; opacity: .75; }
"""

THEME = gr.themes.Soft(
    primary_hue="amber", neutral_hue="stone", font=["Segoe UI", "system-ui", "sans-serif"],
).set(
    button_primary_background_fill="#8a3f12", button_primary_background_fill_hover="#6f310c",
    button_primary_text_color="#ffffff",
    block_label_text_color="*neutral_700", block_title_text_color="*neutral_700",
    block_title_background_fill="none", block_title_padding="0",
)

EXAMPLES = [
    ["A dark, twisty thriller that questions reality", "Any", "Suspenseful", []],
    ["A gentle story about forgiveness between siblings", "Fiction", "Any", []],
    ["How ordinary people lived in ancient Rome", "Nonfiction", "Any", []],
    ["A book to teach children about nature", "Children's", "Happy", []],
]


def book_card(book):
    description = book.description.strip()
    short = description if len(description) <= 190 else description[:190].rsplit(" ", 1)[0] + "…"
    facts = [str(int(book.published_year)) if book.published_year == book.published_year else ""]
    if book.average_rating == book.average_rating:
        facts.append(f"rated {book.average_rating:.1f} of 5")
    image = f'<img src="{escape(book.cover)}" alt="" loading="lazy" onerror="this.remove()">' if book.cover else ""
    more = "" if short == description else (
        f"<details><summary>Full description</summary><p>{escape(description)}</p></details>"
    )
    return (
        f'<article class="book"><div class="cover">{image}</div><div>'
        f"<h3>{escape(book.title)}</h3>"
        f'<p class="byline">{escape(book.byline)}</p>'
        f'<p class="facts">{escape(", ".join(filter(None, facts)))}</p>'
        f"<p>{escape(short)}</p>{more}</div></article>"
    )


def build_app(recommender):
    books = recommender.books
    choices = [(label, position) for position, label in enumerate(books["label"])]
    choices.sort(key=lambda choice: choice[0].lower())

    def recommend(query, shelf, tone, liked):
        if not query.strip() and not liked:
            return '<p class="empty">Describe a book, or pick one you liked.</p>'
        found = recommender.recommend(
            query[:1000], shelf=None if shelf == "Any" else shelf,
            tone=None if tone == "Any" else tone, liked=liked or [],
        )
        cards = "".join(book_card(book) for book in found.itertuples())
        return f'<div class="books">{cards}</div>'

    with gr.Blocks(title="ShelfSense") as app:
        gr.Markdown(f"# ShelfSense\nDescribe the book you're in the mood for. "
                    f"ShelfSense searches {len(books):,} books by meaning, not keywords.")
        query = gr.Textbox(label="What do you want to read?", lines=2,
                           placeholder="A calming story about hope and starting over")
        with gr.Row():
            shelf = gr.Dropdown(["Any", *SHELVES], value="Any", label="Shelf")
            tone = gr.Dropdown(["Any", *TONES], value="Any", label="Mood")
            liked = gr.Dropdown(choices, multiselect=True, max_choices=5, label="Books you liked",
                                info="Nudges results towards your taste")
        button = gr.Button("Find books", variant="primary")
        results = gr.HTML('<p class="empty">Your suggestions appear here.</p>')
        inputs = [query, shelf, tone, liked]
        gr.on([button.click, query.submit], recommend, inputs, results)
        gr.Examples(
            EXAMPLES, inputs,
            example_labels=[example[0] for example in EXAMPLES],
        )
    return app


if __name__ == "__main__":
    build_app(Recommender(load_books())).launch(css=CSS, theme=THEME)
