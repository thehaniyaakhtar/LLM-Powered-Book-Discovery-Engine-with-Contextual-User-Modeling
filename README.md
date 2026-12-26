# ShelfSense

Describe the book you want in your own words, choose a mood, and get suggestions that
match the meaning rather than the keywords.

**Built with:** Python, Sentence Transformers, Hugging Face Transformers, FAISS, Gradio, pandas

> "A dark, twisty thriller that questions reality"

- **Search by meaning** across 5,133 books, using sentence embeddings and FAISS.
- **Mood:** happy, sad, suspenseful, surprising or angry, judged from each book's description.
- **Your taste:** pick books you liked and results lean towards them.
- **Shelves** for fiction, nonfiction and children's books.

## Run it

```bash
git clone https://github.com/thehaniyaakhtar/LLM-Powered-Book-Discovery-Engine-with-Contextual-User-Modeling.git
cd LLM-Powered-Book-Discovery-Engine-with-Contextual-User-Modeling
python -m venv .venv
.venv\Scripts\activate          # Windows; on Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The first start downloads the embedding model and indexes every book, which takes a few
minutes. Later starts reuse the saved index. The first search with a mood is slower too,
because it loads a second model. To do all of that ahead of time:

```bash
python build_index.py --emotions
```

## How it works

1. **Clean the data.** Books need a description of at least 25 words, and only the
   best-known edition of each is kept.
2. **Embed.** `all-MiniLM-L6-v2` turns each description into a vector.
3. **Search.** Your request becomes a vector too, blended with the average of the books you
   liked. FAISS finds the closest descriptions.
4. **Mood.** For the 30 best matches, an emotion model scores each sentence. The strongest
   score for the chosen emotion counts as much as how well the book matches.

`Semantic_Book_Recommender.ipynb` has the original data analysis and experiments, with
notes on three mistakes that were found and corrected later.

## Put it online

The app runs on [Hugging Face Spaces](https://huggingface.co/new-space) with the Gradio SDK.
Run `python build_index.py` first and include the `cache` folder, so it starts quickly.

## Test

```bash
python -m unittest discover -s tests -t .
```

## Limits

- Suggestions depend on publishers' descriptions, which can be vague or promotional.
- Mood is judged from the description, not the book itself.
- Books without a category are only found when the shelf is set to Any.

## Earlier version

![phone-app](https://github.com/user-attachments/assets/62ae20ee-a9f2-4957-beab-0b04ff8e6611)

<img width="1860" height="818" alt="Screenshot (421)" src="https://github.com/user-attachments/assets/e2c89233-b8fb-4dc3-bd96-5e2124f0c482" />
