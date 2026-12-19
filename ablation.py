"""
ablation.py  -  what does each preprocessing step actually buy?

Same corpus, same ranking model (BM25F), only the analysis chain changes:

    raw                 tokenise only
    stopwords           + stopword removal
    stemming            + Porter stemming
    stem+stop           both  (project default)
    stem+stop+bigrams   both + adjacent-word bigram terms ("time_travel")

Reports index size / build time and the same metrics as evaluate.py.
Run:  python ablation.py
"""
import warnings

import pandas as pd

warnings.filterwarnings("ignore")

from evaluate import genre_set, known_item_eval, title_sample, topical_eval
from ir_engine import IRSearchEngine
from preprocess import Preprocessor

CONFIGS = {
    "raw":               dict(stem=False, stopwords=False, bigrams=False),
    "stopwords":         dict(stem=False, stopwords=True,  bigrams=False),
    "stemming":          dict(stem=True,  stopwords=False, bigrams=False),
    "stem+stop":         dict(stem=True,  stopwords=True,  bigrams=False),
    "stem+stop+bigrams": dict(stem=True,  stopwords=True,  bigrams=True),
}


def main():
    rows = []
    titles = None
    for label, cfg in CONFIGS.items():
        engine = IRSearchEngine.from_csv(preprocessor=Preprocessor(**cfg))
        if titles is None:
            titles = title_sample(engine.data)
            genres = engine.data["genre"].apply(genre_set).tolist()
        search = lambda q, k: engine.search(q, k, "bm25f")[0]
        topical = topical_eval(search, genres)
        mrr, s1 = known_item_eval(search, titles)
        st = engine.index.stats()
        rows.append({
            "config": label,
            "vocab": st["vocab_any_field"],
            "postings": st["postings"],
            "build s": round(engine.build_seconds, 2),
            "P@5": topical["P@5"].mean(),
            "P@10": topical["P@10"].mean(),
            "AP@10": topical["AP@10"].mean(),
            "title MRR@10": mrr,
            "title Success@1": s1,
        })
        print(f"done: {label}")

    out = pd.DataFrame(rows)
    print("\n=== Preprocessing ablation (model = BM25F) ===")
    print(out.round(3).to_string(index=False))
    out.to_csv("ablation_results.csv", index=False)
    print("\nSaved ablation_results.csv")


if __name__ == "__main__":
    main()
